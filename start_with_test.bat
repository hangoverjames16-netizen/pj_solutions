@echo off
echo Starting RAID Monitoring System with Test...
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python not found. Please install Python 3.7+ and add it to PATH.
    pause
    exit /b 1
)

REM Install dependencies if needed
echo Installing dependencies...
pip install -r requirements.txt

REM Start the server in background
echo Starting server...
start /B python Check_StatusHDD^&Raid.py

REM Wait for server to start
echo Waiting for server to start...
timeout /t 5 /nobreak >nul

REM Test the server
echo Testing server endpoints...
python test_fix.py

if errorlevel 1 (
    echo.
    echo Server test failed. Check the logs for errors.
    pause
    exit /b 1
) else (
    echo.
    echo Server is running successfully!
    echo Dashboard available at: http://localhost:5400
    echo.
    echo Press any key to stop the server...
    pause >nul
    
    REM Stop the server
    taskkill /f /im python.exe >nul 2>&1
    echo Server stopped.
)
