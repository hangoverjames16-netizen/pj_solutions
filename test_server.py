#!/usr/bin/env python3
"""
Simple server test that starts the server and tests endpoints
"""

import subprocess
import time
import requests
import sys
import os

def start_server():
    """Start the server in background"""
    try:
        print("Starting server...")
        process = subprocess.Popen([
            sys.executable, "Check_StatusHDD&Raid.py"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Wait for server to start
        time.sleep(5)
        
        return process
    except Exception as e:
        print(f"Error starting server: {e}")
        return None

def test_endpoints():
    """Test the server endpoints"""
    try:
        print("Testing /health endpoint...")
        response = requests.get('http://localhost:5400/health', timeout=5)
        if response.status_code == 200:
            print("✓ Health endpoint working")
        else:
            print(f"✗ Health endpoint failed: {response.status_code}")
            return False
        
        print("Testing /status endpoint...")
        response = requests.get('http://localhost:5400/status', timeout=10)
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list) and len(data) > 0:
                print("✓ Status endpoint working")
                print(f"  Found {len(data)} plaza(s)")
                return True
            else:
                print("✗ Status endpoint returned invalid data")
                return False
        else:
            print(f"✗ Status endpoint failed: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("✗ Server not responding")
        return False
    except Exception as e:
        print(f"✗ Error testing endpoints: {e}")
        return False

def main():
    print("RAID Monitoring System - Server Test")
    print("=" * 40)
    
    # Start server
    server_process = start_server()
    if not server_process:
        print("Failed to start server")
        return False
    
    try:
        # Test endpoints
        success = test_endpoints()
        
        if success:
            print("\n✓ Server is working correctly!")
            print("Dashboard available at: http://localhost:5400")
            print("\nPress Enter to stop the server...")
            input()
        else:
            print("\n✗ Server test failed")
        
        return success
        
    finally:
        # Stop server
        print("Stopping server...")
        server_process.terminate()
        server_process.wait()

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
