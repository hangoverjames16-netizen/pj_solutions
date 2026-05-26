import os
import re
import socket
import json
import queue
import yaml
import logging
import random
import paramiko
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from flask import Flask, jsonify, render_template, Response, stream_with_context
from logging.handlers import TimedRotatingFileHandler

# ---------------- Logging Setup ----------------
os.makedirs("logs", exist_ok=True)

# ใช้ TimedRotatingFileHandler แทน RotatingFileHandler
# delay=True → เปิดไฟล์เฉพาะตอน write จริง แก้ WinError 32 บน Windows multithread
log_handler = TimedRotatingFileHandler(
    "logs/check_HDD.log",
    when="midnight",
    backupCount=7,
    encoding="utf-8",
    delay=True,
)
log_formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
log_handler.setFormatter(log_formatter)

logging.basicConfig(level=logging.INFO, handlers=[log_handler])
logger = logging.getLogger(__name__)

# ปิด paramiko debug/info noise ที่ทำให้ log ล้นและ trigger rotate บ่อย
logging.getLogger("paramiko").setLevel(logging.WARNING)

# ---------------- Flask Setup ----------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")
STATIC_DIR = os.path.join(BASE_DIR, "static")
app = Flask(__name__, template_folder=TEMPLATE_DIR, static_folder=STATIC_DIR)

server_status_cache = {}   # { plaza_name: { plaza, servers, order } }
plaza_order: dict[str, int] = {}   # { plaza_name: index ตาม config }
server_order: dict[str, dict[str, int]] = {}  # { plaza_name: { host: index } }
cache_lock = threading.Lock()
last_scan_time: str = ""   # timestamp ของ scan ล่าสุด

_sse_subscribers: list[queue.Queue] = []
_sse_lock = threading.Lock()

# ---------------- Load Config ----------------
def load_config():
    try:
        config_file = "config.toon"
        if not os.path.exists(config_file):
            logger.error(f"{config_file} not found")
            return {}
        with open(config_file, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        if "server_list" not in cfg:
            logger.error("Missing 'server_list' in config file")
            return {}
        return cfg
    except yaml.YAMLError as e:
        logger.error(f"Invalid TOON/YAML: {e}")
        return {}
    except Exception as e:
        logger.error(f"Error loading config: {e}")
        return {}

# ---------------- SSH Key Check ----------------
def check_ssh_key_exists(key_path: str) -> bool:
    try:
        if not os.path.exists(key_path):
            logger.error(f"SSH key file not found: {key_path}")
            return False
        if os.name != "nt":
            stat = os.stat(key_path)
            if stat.st_mode & 0o777 != 0o600:
                logger.warning(f"SSH key {key_path} permissions incorrect, fixing...")
                os.chmod(key_path, 0o600)
        return True
    except Exception as e:
        logger.error(f"Error checking SSH key: {e}")
        return False

# ---------------- SSH Execute ----------------
def execute_ssh_command(host: str, command: str, config: dict):
    ssh = None
    try:
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        key_path = config.get("ssh_key_path", "kaweephat.pem")
        username = config.get("ssh_user", "kaweephs")
        if not check_ssh_key_exists(key_path):
            return None
        ssh.connect(hostname=host, username=username, key_filename=key_path, timeout=10)
        _, stdout, stderr = ssh.exec_command(command, timeout=30)
        output, error = stdout.read().decode(), stderr.read().decode()
        if error:
            logger.warning(f"SSH stderr on {host}: {error.strip()}")
        return output.strip()
    except Exception as e:
        logger.error(f"SSH connection failed for {host}: {e}")
        return None
    finally:
        if ssh:
            ssh.close()

# ---------------- HDD Status Helpers ----------------
# Shared status constants
_STATUS_NOT_FOUND = "Not Found"
_STATUS_HEALTHY   = "Healthy"
_STATUS_NO_RAID   = "No RAID"


def _sanitize_output(s: str, max_len: int = 1024) -> str:
    if not s:
        return ""
    try:
        s = str(s)
    except Exception:
        return ""
    s = re.sub(r'[^\x09\x0A\x0D\x20-\x7E]', '', s)
    return s.strip()[:max_len]


def _parse_lsblk_status(lsblk_out: str) -> str:
    """
    แปลผล output จาก `lsblk -dno NAME,SIZE,TYPE /dev/sdX`
    ไม่ต้อง sudo — ถ้า disk มีอยู่ lsblk คืนข้อมูล ถ้าไม่มีคืน not_found
    """
    raw = _sanitize_output(lsblk_out)
    if not raw or "not_found" in raw.lower():
        return _STATUS_NOT_FOUND
    return _STATUS_HEALTHY


# ---------------- RAID Status Helper ----------------
def _parse_raid_status(mdstat_out: str) -> str:
    """
    แปลผลจาก `cat /proc/mdstat`
    - ไม่มี md device เลย       → _STATUS_NO_RAID
    - มี array และ active        → "Active"
    - มี [U_] หรือ degraded      → "Degraded"
    - recovery/reshape/resync    → "Rebuilding"
    - อื่นๆ                      → "Unknown"
    """
    raw = _sanitize_output(mdstat_out, max_len=8192).lower()

    if not raw or "personalities" not in raw:
        return _STATUS_NO_RAID

    # ไม่มี md device เลย
    if not re.search(r"^md\d+", raw, re.MULTILINE):
        return _STATUS_NO_RAID

    # กำลัง rebuild/resync
    if re.search(r"(resync|recovery|reshape|check)", raw):
        return "Rebuilding"

    # มี disk failed ใน array [UUU_] หรือ [_U]
    if re.search(r"\[[\w]*_[\w]*\]", raw):
        return "Degraded"

    # active และ disk ครบ
    if re.search(r"active", raw):
        return "Active"

    return "Unknown"


# ---------------- RAID per-disk Status ----------------
def _parse_raid_disk_status(mdstat_out: str, disk: str) -> str:
    """
    ตรวจสถานะของ disk หนึ่งตัว (sda หรือ sdb) ใน /proc/mdstat
    - ถ้า disk ไม่ได้อยู่ใน RAID array เลย  → _STATUS_NO_RAID
    - disk อยู่ใน array และ active (U)        → "Active"
    - disk อยู่ใน array แต่ faulty (F/_)      → "Faulty"
    - กำลัง rebuild/resync                    → "Rebuilding"
    """
    raw = _sanitize_output(mdstat_out, max_len=8192)
    low = raw.lower()

    if not raw or "personalities" not in low:
        return _STATUS_NO_RAID

    # ตรวจว่า disk นี้อยู่ใน array ไหนบ้าง
    disk_in_array = re.search(rf"{re.escape(disk)}\[", low)
    if not disk_in_array:
        return _STATUS_NO_RAID

    # กำลัง rebuild
    if re.search(r"(resync|recovery|reshape|check)", low):
        return "Rebuilding"

    # faulty: disk ถูก mark [F] หรืออยู่ใน _
    if re.search(rf"{re.escape(disk)}\[\d+\]\(F\)", low):
        return "Faulty"

    # active
    return "Active"


# ---------------- Generate Demo Data ----------------
def generate_demo_data(host: str):
    sda_status = random.choice(["Healthy", "Healthy", _STATUS_NOT_FOUND])
    sdb_status = random.choice(["Healthy", "Healthy", _STATUS_NOT_FOUND])
    disk_size = random.choice(["458G", "938G", "916G"])
    usage_percent = random.randint(10, 80)
    disk_usage = f"{random.randint(10, 300)}G"
    logger.info(f"[DEMO] {host} | sda={sda_status}, sdb={sdb_status}")
    return {
        "host":         host,
        "disk_usage":   disk_usage,
        "disk_size":    disk_size,
        "disk_percent": f"{usage_percent}%",
        "sda_status":   sda_status,
        "sdb_status":   sdb_status,
        "raid_status":     _STATUS_NO_RAID,
        "raid_sda_status": _STATUS_NO_RAID,
        "raid_sdb_status": _STATUS_NO_RAID,
        "status":          "demo",
        "last_check":   datetime.now().isoformat()
    }

# ---------------- Check HDD Helpers ----------------
_HDD_COMMANDS = {
    "df":     "df -h / | tail -1",
    "sda":    "lsblk -dno NAME,SIZE,TYPE /dev/sda 2>/dev/null || echo 'sda_not_found'",
    "sdb":    "lsblk -dno NAME,SIZE,TYPE /dev/sdb 2>/dev/null || echo 'sdb_not_found'",
    "mdstat": "cat /proc/mdstat 2>/dev/null || echo 'no_mdstat'",
}


def _run_commands(host: str, config: dict) -> dict:
    """รัน commands ทั้งหมดบน host — คืน dict ของ output แต่ละคำสั่ง"""
    results = {}
    for k, cmd in _HDD_COMMANDS.items():
        try:
            results[k] = execute_ssh_command(host, cmd, config) or ""
        except Exception as exc:
            logger.warning(f"Command {k} failed on {host}: {exc}")
            results[k] = ""
    return results


def _parse_df_output(df_raw: str) -> tuple[str, str, str]:
    """แปลผล df output — คืน (disk_size, disk_usage, disk_percent)"""
    df_safe = _sanitize_output(df_raw)
    if not df_safe:
        return "Unknown", "Unknown", "Unknown"
    parts = df_safe.split()
    if len(parts) >= 5:
        return parts[1][:64], parts[2][:64], parts[4][:8]
    m = re.search(r"(\d{1,3}%)", df_safe)
    disk_percent = m.group(1) if m else "Unknown"
    return "Unknown", "Unknown", disk_percent


# ---------------- Check HDD ----------------
def check_hdd_status(host: str, config: dict):
    try:
        if not execute_ssh_command(host, "echo ok", config):
            return generate_demo_data(host)

        results         = _run_commands(host, config)
        mdstat_raw      = results.get("mdstat", "")
        disk_size, disk_usage, disk_percent = _parse_df_output(results.get("df", ""))

        sda_status      = _parse_lsblk_status(results.get("sda", ""))
        sdb_status      = _parse_lsblk_status(results.get("sdb", ""))
        raid_status     = _parse_raid_status(mdstat_raw)
        raid_sda_status = _parse_raid_disk_status(mdstat_raw, "sda")
        raid_sdb_status = _parse_raid_disk_status(mdstat_raw, "sdb")

        logger.info(
            f"[CHECK] {host} | sda={sda_status}, sdb={sdb_status}, "
            f"raid={raid_status} (sda:{raid_sda_status} sdb:{raid_sdb_status}), "
            f"usage={disk_usage}/{disk_size} ({disk_percent})"
        )
        logger.debug(f"[MDSTAT] {host} raw={mdstat_raw!r}")

        return {
            "host":            host,
            "disk_usage":      disk_usage,
            "disk_size":       disk_size,
            "disk_percent":    disk_percent,
            "sda_status":      sda_status,
            "sdb_status":      sdb_status,
            "raid_status":     raid_status,
            "raid_sda_status": raid_sda_status,
            "raid_sdb_status": raid_sdb_status,
            "status":          "online",
            "last_check":      datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error checking HDD for {host}: {e}")
        return generate_demo_data(host)

# ---------------- SSE ----------------
def _broadcast_sse(event: str, data: dict):
    payload = f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
    with _sse_lock:
        dead = []
        for q in _sse_subscribers:
            try:
                q.put_nowait(payload)
            except queue.Full:
                dead.append(q)
        for q in dead:
            _sse_subscribers.remove(q)

# ---------------- Background Update ----------------
def _check_one_server(srv: dict, plaza_name: str, config: dict):
    host = srv.get("host", "")
    info = check_hdd_status(host, config)
    info["name"]  = srv.get("Name", "Unknown")
    info["plaza"] = plaza_name
    with cache_lock:
        if plaza_name not in server_status_cache:
            server_status_cache[plaza_name] = {"plaza": plaza_name, "servers": []}
        servers = server_status_cache[plaza_name]["servers"]
        for i, s in enumerate(servers):
            if s.get("host") == host:
                servers[i] = info
                break
        else:
            servers.append(info)
    with cache_lock:
        pname = plaza_name
        p_idx  = plaza_order.get(pname, 9999)
        s_idx  = server_order.get(pname, {}).get(host, 9999)
    info["plaza_order"]  = p_idx
    info["server_order"] = s_idx
    _broadcast_sse("server_update", info)
    return info


def _build_task_list(config: dict) -> list[tuple]:
    """สร้าง list ของ (srv, plaza_name) จาก config และเตรียม cache + order"""
    tasks = []
    for p_idx, plaza in enumerate(config.get("server_list", [])):
        plaza_name = plaza.get("Plaza", "Unknown")
        with cache_lock:
            plaza_order[plaza_name] = p_idx
            if plaza_name not in server_status_cache:
                server_status_cache[plaza_name] = {"plaza": plaza_name, "servers": []}
            if plaza_name not in server_order:
                server_order[plaza_name] = {}
        for s_idx, srv in enumerate(plaza.get("servers", [])):
            host = srv.get("host", "")
            with cache_lock:
                server_order[plaza_name][host] = s_idx
            tasks.append((srv, plaza_name))
    return tasks


def _run_scan(tasks: list[tuple], config: dict) -> None:
    """รัน concurrent scan และ log error ถ้า task ใดล้มเหลว"""
    max_workers = min(32, len(tasks)) if tasks else 1
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(_check_one_server, srv, plaza_name, config): (srv, plaza_name)
            for srv, plaza_name in tasks
        }
        for future in as_completed(futures):
            try:
                future.result()
            except Exception as exc:
                srv, plaza_name = futures[future]
                logger.error(f"Task failed {srv.get('host','?')} [{plaza_name}]: {exc}")


def update_server_status():
    while True:
        config = load_config()
        if not config:
            logger.error("Failed to load config, retrying in 5 min...")
            time.sleep(300)
            continue

        _broadcast_sse("scan_start", {"timestamp": datetime.now().isoformat()})
        _run_scan(_build_task_list(config), config)

        total = sum(len(v["servers"]) for v in server_status_cache.values())
        logger.info(f"[UPDATE] Scan complete — {total} servers.")
        global last_scan_time
        last_scan_time = datetime.now().isoformat()
        _broadcast_sse("scan_done", {
            "timestamp": last_scan_time,
            "total":     total,
        })
        time.sleep(config.get("interval_seconds", 1800))


def get_server_status():
    with cache_lock:
        plazas = list(server_status_cache.values())
        # sort plaza ตาม config order
        plazas.sort(key=lambda p: plaza_order.get(p["plaza"], 9999))
        # sort servers ในแต่ละ plaza ตาม config order
        for p in plazas:
            pname = p["plaza"]
            p["servers"].sort(
                key=lambda s, _pname=pname: server_order.get(_pname, {}).get(s.get("host", ""), 9999)
            )
        return plazas if plazas else []

# ---------------- Flask Routes ----------------
@app.route("/", methods=["GET"])
def index():
    if not os.path.exists(TEMPLATE_DIR):
        return "Template folder not found", 500
    if not os.path.exists(os.path.join(TEMPLATE_DIR, "dashboard.html")):
        return "dashboard.html not found", 500
    return render_template("dashboard.html")


@app.route("/status", methods=["GET"])
def status():
    data = get_server_status()
    return jsonify(data if data else [{"error": "No data"}])


@app.route("/status/stream", methods=["GET"])
def status_stream():
    # ไม่ใช้ stream_with_context เพื่อหลีกเลี่ยง LookupError ใน Python 3.14+
    # เตรียม cached data ขณะยังอยู่ใน request context ก่อน
    q: queue.Queue = queue.Queue(maxsize=256)
    with _sse_lock:
        _sse_subscribers.append(q)

    cached = get_server_status()
    init_chunks: list = []
    for plaza_data in cached:
        p_idx = plaza_order.get(plaza_data["plaza"], 9999)
        for srv in plaza_data.get("servers", []):
            host    = srv.get("host", "")
            s_order = server_order.get(plaza_data["plaza"], {}).get(host, 9999)
            payload = {"plaza": plaza_data["plaza"], "plaza_order": p_idx,
                       "server_order": s_order, **srv}
            init_chunks.append(
                f"event: server_update\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"
            )
    if cached and last_scan_time:
        total_cached = sum(len(p.get("servers", [])) for p in cached)
        init_chunks.append(
            f"event: scan_done\ndata: "
            f"{json.dumps({'timestamp': last_scan_time, 'total': total_cached})}\n\n"
        )

    def generate():
        try:
            yield from init_chunks
            while True:
                try:
                    yield q.get(timeout=30)
                except queue.Empty:
                    yield ": keepalive\n\n"
        except GeneratorExit:
            pass
        finally:
            with _sse_lock:
                if q in _sse_subscribers:
                    _sse_subscribers.remove(q)

    return Response(
        generate(),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )


@app.route("/hostname", methods=["GET"])
def get_hostname():
    return jsonify({"hostname": socket.gethostname()})


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "timestamp": datetime.now().isoformat()})


@app.route("/config", methods=["GET"])
def get_config():
    config = load_config()
    if not config:
        return jsonify({"error": "Config not found"}), 500
    return jsonify({
        "interval_seconds": config.get("interval_seconds"),
        "server_list":      config.get("server_list", [])
    })

# ---------------- Main ----------------
def start_background_thread():
    thread = threading.Thread(target=update_server_status, daemon=True)
    thread.start()
    logger.info("Background thread started")


if __name__ == "__main__":
    start_background_thread()
    port        = int(os.getenv("PORT", "5436"))
    server_name = socket.gethostname()
    logger.info(f"Starting HDD monitor — bind {server_name}:{port}")
    logger.info(f"Dashboard → http://{server_name}:{port}")
    app.run(host=server_name, port=port, debug=False, threaded=True)