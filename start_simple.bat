@echo off
echo Starting RAID Monitoring System...
echo.

REM Check if Python is available
py --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python not found. Please install Python 3.7+ and add it to PATH.
    pause
    exit /b 1
)

REM Install dependencies if needed
echo Installing dependencies...
py -m pip install -r requirements.txt

REM Start the server
echo Starting server...
echo Dashboard will be available at: http://localhost:5400
echo Press Ctrl+C to stop the server
echo.

py "Check_StatusHDD&Raid.py"
