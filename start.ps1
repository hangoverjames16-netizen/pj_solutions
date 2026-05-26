# RAID Disk Monitoring System - PowerShell Start Script

Write-Host "Starting RAID Disk Monitoring System..." -ForegroundColor Green
Write-Host ""

# Check if Python is installed
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✓ Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Error: Python is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Python 3.7+ and try again" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

# Check if requirements are installed
Write-Host "Checking dependencies..." -ForegroundColor Yellow
try {
    python -c "import flask, paramiko" 2>$null
    Write-Host "✓ Dependencies are installed" -ForegroundColor Green
} catch {
    Write-Host "Installing dependencies..." -ForegroundColor Yellow
    pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host "✗ Error: Failed to install dependencies" -ForegroundColor Red
        Read-Host "Press Enter to exit"
        exit 1
    }
}

# Run setup check
Write-Host "Running setup check..." -ForegroundColor Yellow
python setup.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ Setup check failed. Please fix the issues and try again." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

# Start the monitoring system
Write-Host ""
Write-Host "Starting monitoring system..." -ForegroundColor Green
Write-Host "Dashboard will be available at: http://localhost:5000" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop the system" -ForegroundColor Yellow
Write-Host ""

python "Check_StatusHDD&Raid.py"

Read-Host "Press Enter to exit"
