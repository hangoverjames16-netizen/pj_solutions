@echo off
setlocal

echo Building executable for MonitoringDisk_IPC...
echo.

REM Check for PyInstaller
py -m PyInstaller --version >nul 2>&1
if errorlevel 1 (
    echo PyInstaller not found. Installing...
    py -m pip install pyinstaller
    if errorlevel 1 (
        echo Failed to install PyInstaller. Please install it manually: pip install pyinstaller
        pause
        exit /b 1
    )
)

REM Set app name and main script
set APP_NAME=MonitoringDiskIPC
set SCRIPT_FILE=Check_StatusHDD.py

REM Clean previous builds
echo Cleaning up previous builds...
if exist "%APP_NAME%.spec" del "%APP_NAME%.spec"
if exist "dist" rmdir /s /q "dist"
if exist "build" rmdir /s /q "build"
echo.

echo Starting PyInstaller build...
echo This may take a few minutes.
echo.

py -m PyInstaller --noconfirm --onefile --name "%APP_NAME%" ^
 --add-data "templates;templates" ^
 --add-data "static;static" ^
 --hidden-import "bcrypt" ^
 --hidden-import "nacl" ^
 "%SCRIPT_FILE%"

if errorlevel 1 (
    echo.
    echo **********************************
    echo *  PyInstaller build FAILED!     *
    echo **********************************
    echo Check the output above for errors.
    echo.
    pause
    exit /b 1
)

echo.
echo **********************************
echo *  PyInstaller build SUCCEEDED!  *
echo **********************************
echo.
echo Executable created in the 'dist' folder.
echo.
echo IMPORTANT:
echo You MUST copy 'config.toon' and your SSH private key (e.g., 'kaweephat.pem')
echo to the 'dist' folder, next to the '%APP_NAME%.exe' file.
echo.

pause
endlocal
