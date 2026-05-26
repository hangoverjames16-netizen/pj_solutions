@echo off
echo Starting RAID Disk Monitoring System...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.7+ and try again
    pause
    exit /b 1
)

REM Check if requirements are installed
echo Checking dependencies...
python -c "import flask, paramiko" >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo Error: Failed to install dependencies
        pause
        exit /b 1
    )
)

REM Run setup check
echo Running setup check...
python setup.py
if errorlevel 1 (
    echo Setup check failed. Please fix the issues and try again.
    pause
    exit /b 1
)

REM Start the monitoring system
echo.
echo Starting monitoring system...
echo Dashboard will be available at: http://localhost:5000
echo Press Ctrl+C to stop the system
echo.
python Check_StatusHDD&Raid.py

pause
