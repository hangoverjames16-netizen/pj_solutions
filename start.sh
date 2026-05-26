#!/bin/bash

echo "Starting RAID Disk Monitoring System..."
echo

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed or not in PATH"
    echo "Please install Python 3.7+ and try again"
    exit 1
fi

# Check if requirements are installed
echo "Checking dependencies..."
if ! python3 -c "import flask, paramiko" &> /dev/null; then
    echo "Installing dependencies..."
    pip3 install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "Error: Failed to install dependencies"
        exit 1
    fi
fi

# Run setup check
echo "Running setup check..."
python3 setup.py
if [ $? -ne 0 ]; then
    echo "Setup check failed. Please fix the issues and try again."
    exit 1
fi

# Start the monitoring system
echo
echo "Starting monitoring system..."
echo "Dashboard will be available at: http://localhost:5000"
echo "Press Ctrl+C to stop the system"
echo
python3 Check_StatusHDD\&Raid.py
