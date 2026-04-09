#!/usr/bin/env python
"""
Test script for Phishing Detection API
Run this to verify the server is working correctly
"""

import sys
import json
from pathlib import Path

# Add project root to path
ROOT = Path(__file__).parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    import httpx
    import asyncio
except ImportError:
    print("Installing required packages...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "httpx", "-q"])
    import httpx
    import asyncio


async def test_health():
    """Test health endpoint"""
    print("\n" + "="*60)
    print("TEST 1: Health Check")
    print("="*60)
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get("http://localhost:8000/health")
            print(f"Status: {response.status_code}")
            print(f"Response: {json.dumps(response.json(), indent=2)}")
            return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


async def test_scan_safe_url():
    """Test scanning a known safe URL"""
    print("\n" + "="*60)
    print("TEST 2: Scan Safe URL (example.com)")
    print("="*60)
    try:
        payload = {
            "url": "https://example.com",
            "js_trace": ""
        }
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                "http://localhost:8000/api/scan",
                json=payload
            )
            print(f"Status: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"Verdict: {data.get('verdict')}")
                print(f"Confidence: {data.get('confidence')}")
                print(f"Full response:\n{json.dumps(data, indent=2)}")
                return True
            else:
                print(f"Error response: {response.text}")
                return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


async def test_history():
    """Test getting scan history"""
    print("\n" + "="*60)
    print("TEST 3: Get Scan History")
    print("="*60)
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get("http://localhost:8000/api/history")
            print(f"Status: {response.status_code}")
            print(f"Response: {json.dumps(response.json(), indent=2)}")
            return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


async def test_invalid_url():
    """Test with invalid URL format"""
    print("\n" + "="*60)
    print("TEST 4: Invalid URL Handling")
    print("="*60)
    try:
        payload = {
            "url": "not a valid url",
            "js_trace": ""
        }
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                "http://localhost:8000/api/scan",
                json=payload
            )
            print(f"Status: {response.status_code}")
            print(f"Response: {response.text[:200]}")
            # Should handle gracefully
            return response.status_code in [200, 400, 422]
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


async def main():
    """Run all tests"""
    print("\n" + "█"*60)
    print("█  PHISHING DETECTION API TEST SUITE")
    print("█"*60)
    print("\nServer: http://localhost:8000")
    print("Testing endpoints and functionality...\n")
    
    results = []
    
    # Run tests
    results.append(("Health Check", await test_health()))
    results.append(("Scan Safe URL", await test_scan_safe_url()))
    results.append(("Get History", await test_history()))
    results.append(("Invalid URL Handling", await test_invalid_url()))
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status:8} | {test_name}")
    
    print("="*60)
    print(f"Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! API is working correctly.")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Check server logs.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
