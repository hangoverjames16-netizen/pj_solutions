#!/usr/bin/env python3
"""
Quick test to verify the server can start without syntax errors
"""

import sys
import os

def test_import():
    """Test if the main module can be imported"""
    try:
        print("Testing import...")
        # Use importlib to import the module with special characters
        import importlib.util
        spec = importlib.util.spec_from_file_location("Check_StatusHDD_Raid", "Check_StatusHDD&Raid.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        print("✓ Import successful")
        return True
    except SyntaxError as e:
        print(f"✗ Syntax Error: {e}")
        return False
    except ImportError as e:
        print(f"✗ Import Error: {e}")
        return False
    except Exception as e:
        print(f"✗ Unexpected Error: {e}")
        return False

def test_config_loading():
    """Test if config can be loaded"""
    try:
        print("Testing config loading...")
        import importlib.util
        spec = importlib.util.spec_from_file_location("Check_StatusHDD_Raid", "Check_StatusHDD&Raid.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        config = module.load_config()
        if config:
            print("✓ Config loaded successfully")
            return True
        else:
            print("✗ Config loading failed")
            return False
    except Exception as e:
        print(f"✗ Config loading error: {e}")
        return False

def test_demo_data():
    """Test if demo data can be generated"""
    try:
        print("Testing demo data generation...")
        import importlib.util
        spec = importlib.util.spec_from_file_location("Check_StatusHDD_Raid", "Check_StatusHDD&Raid.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        demo = module.generate_demo_data("test-host")
        if demo and isinstance(demo, dict):
            print("✓ Demo data generated successfully")
            return True
        else:
            print("✗ Demo data generation failed")
            return False
    except Exception as e:
        print(f"✗ Demo data error: {e}")
        return False

def main():
    print("RAID Monitoring System - Quick Test")
    print("=" * 40)
    
    tests = [
        test_import,
        test_config_loading,
        test_demo_data
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"✗ Test failed with exception: {e}")
    
    print("\n" + "=" * 40)
    print(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✓ All tests passed! The server should start correctly.")
        return True
    else:
        print("✗ Some tests failed. Please check the issues above.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
