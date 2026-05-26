# RAID Disk Monitoring System

A web-based monitoring system for RAID disk status across multiple servers and plazas.

## Features

- **Real-time RAID Monitoring**: Monitor RAID status, disk health, and usage across multiple servers
- **Multi-Plaza Support**: Organize servers by plaza/location
- **Web Dashboard**: Beautiful, responsive web interface with real-time updates
- **SSH-based Monitoring**: Secure SSH connections using key-based authentication
- **Automatic Fallback**: Demo data generation when servers are unreachable
- **Logging**: Comprehensive logging with rotation
- **Thread-safe**: Background monitoring with thread-safe data access

## Requirements

- Python 3.7+
- SSH key file for server access
- Network access to monitored servers

## Installation

1. **Clone or download the project files**

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure SSH access**:
   - Place your SSH private key file in the project directory
   - Update `config.json` with the correct key path and username
   - Ensure the key has proper permissions (600 on Unix systems)

4. **Configure servers**:
   - Edit `config.json` to add your server information
   - Each plaza can contain multiple servers
   - Each server needs a host IP and name

## Configuration

The `config.json` file contains all configuration settings:

```json
{
    "ssh_user": "your_username",
    "ssh_key_path": "your_key.pem",
    "interval_seconds": 1800,
    "server_list": [
        {
            "Plaza": "Plaza Name",
            "servers": [
                {"host": "192.168.1.10", "Name": "SERVER01"},
                {"host": "192.168.1.11", "Name": "SERVER02"}
            ]
        }
    ]
}
```

### Configuration Options

- `ssh_user`: SSH username for server access
- `ssh_key_path`: Path to SSH private key file
- `interval_seconds`: How often to check server status (default: 1800 = 30 minutes)
- `server_list`: Array of plaza configurations
  - `Plaza`: Name of the plaza/location
  - `servers`: Array of servers in this plaza
    - `host`: Server IP address
    - `Name`: Server name/identifier

## Usage

### Starting the Server

1. **Basic start**:
   ```bash
   python Check_StatusHDD&Raid.py
   ```

2. **Using the provided scripts**:
   - Windows: `start.bat` or `start_fixed.bat`
   - Linux/Mac: `start.sh`
   - PowerShell: `start.ps1`

3. **Custom port**:
   ```bash
   PORT=8080 python Check_StatusHDD&Raid.py
   ```

### Accessing the Dashboard

Once started, access the web dashboard at:
- `http://localhost:5400` (default port)
- `http://your-server-ip:5400` (for remote access)

### API Endpoints

- `GET /` - Main dashboard
- `GET /status` - JSON API for server status
- `GET /health` - Health check endpoint
- `GET /config` - Configuration information (read-only)

## Testing

Run the test suite to verify your setup:

```bash
python test_connection.py
```

This will test:
- Configuration file loading
- Demo data generation
- Required file structure

## Monitoring Commands

The system executes these commands on each server:

1. **RAID Status**: `sudo mdadm --detail /dev/md0`
2. **Disk Usage**: `df -h /`
3. **Disk Health (sda)**: `sudo smartctl -a /dev/sda`
4. **Disk Health (sdb)**: `sudo smartctl -a /dev/sdb`
5. **Device Check**: `lsblk /dev/sda` and `lsblk /dev/sdb`

## Troubleshooting

### Common Issues

1. **SSH Connection Failed**:
   - Verify SSH key file exists and has correct permissions
   - Check username and host IP in config.json
   - Ensure network connectivity to servers

2. **Permission Denied**:
   - SSH key should have 600 permissions on Unix systems
   - Ensure the key is not password-protected or provide the password

3. **Commands Not Found**:
   - Ensure `mdadm`, `smartctl`, and `lsblk` are installed on target servers
   - Verify sudo access for these commands

4. **No Data Displayed**:
   - Check server logs in `logs/check_raid.log`
   - Verify configuration file format
   - Test individual server connectivity

### Log Files

- Main log: `logs/check_raid.log`
- Rotated logs: `logs/check_raid.log.1`, `logs/check_raid.log.2`, etc.

### Debug Mode

For debugging, you can temporarily enable Flask debug mode by changing:
```python
app.run(host="0.0.0.0", port=port, debug=True)
```

## Security Considerations

- Keep SSH private keys secure and restrict access
- Use firewall rules to limit access to the monitoring port
- Consider using HTTPS in production
- Regularly update dependencies for security patches

## File Structure

```
MonitoringRAID_Disk_IPC/
├── Check_StatusHDD&Raid.py    # Main application
├── config.json                # Configuration file
├── requirements.txt           # Python dependencies
├── test_connection.py         # Test suite
├── start.bat                  # Windows startup script
├── start.sh                   # Linux/Mac startup script
├── templates/
│   └── dashboard.html         # Web dashboard template
├── static/
│   ├── dashboard.js           # Dashboard JavaScript
│   └── styles.css             # Dashboard styles
├── image/
│   └── cardano.ico            # Favicon
└── logs/                      # Log files directory
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is provided as-is for monitoring RAID disk systems.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review the log files
3. Run the test suite
4. Verify your configuration
