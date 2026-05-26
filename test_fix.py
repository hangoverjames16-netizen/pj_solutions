#!/usr/bin/env python3
"""
Test script to verify the status endpoint fix
"""

import requests
import json
import time
import sys

def test_status_endpoint():
    """Test the /status endpoint"""
    try:
        print("Testing /status endpoint...")
        response = requests.get('http://localhost:5400/status', timeout=10)
        
        print(f"Status Code: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Data Type: {type(data)}")
            print(f"Data Length: {len(data) if isinstance(data, list) else 'Not a list'}")
            
            if isinstance(data, list) and len(data) > 0:
                print("✓ Status endpoint working correctly!")
                print(f"Found {len(data)} plaza(s)")
                
                for i, plaza in enumerate(data[:2]):  # Show first 2 plazas
                    print(f"  Plaza {i+1}: {plaza.get('plaza', 'Unknown')}")
                    print(f"    Servers: {len(plaza.get('servers', []))}")
                
                return True
            else:
                print("✗ Data is not in expected format")
                return False
        else:
            print(f"✗ HTTP Error: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("✗ Connection Error: Server not running or not accessible")
        return False
    except requests.exceptions.Timeout:
        print("✗ Timeout Error: Server took too long to respond")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def test_health_endpoint():
    """Test the /health endpoint"""
    try:
        print("\nTesting /health endpoint...")
        response = requests.get('http://localhost:5400/health', timeout=5)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✓ Health endpoint working correctly!")
            print(f"Status: {data.get('status', 'Unknown')}")
            return True
        else:
            print(f"✗ HTTP Error: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def main():
    print("RAID Monitoring System - Endpoint Test")
    print("=" * 40)
    
    # Wait a moment for server to start
    print("Waiting for server to be ready...")
    time.sleep(3)
    
    # Test endpoints
    health_ok = test_health_endpoint()
    status_ok = test_status_endpoint()
    
    print("\n" + "=" * 40)
    print("Test Results:")
    print(f"Health Endpoint: {'✓ PASS' if health_ok else '✗ FAIL'}")
    print(f"Status Endpoint: {'✓ PASS' if status_ok else '✗ FAIL'}")
    
    if health_ok and status_ok:
        print("\n✓ All tests passed! The server is working correctly.")
        return True
    else:
        print("\n✗ Some tests failed. Please check the server.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
