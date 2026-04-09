import httpx
import json
import sys
from datetime import datetime

print(f"\n{'='*60}")
print(f"🔍 PHISHING DETECTOR - COMPREHENSIVE SYSTEM TEST")
print(f"{'='*60}")
print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

base_url = "http://localhost:8000"
all_passed = True

# Test 1: Health Check
print("1️⃣  HEALTH CHECK")
try:
    response = httpx.get(f"{base_url}/health", timeout=5)
    if response.status_code == 200:
        data = response.json()
        print(f"   ✅ Status: {response.status_code}")
        print(f"   Status: {data.get('status')}")
        print(f"   Model Loaded: {data.get('model_loaded')}")
        print(f"   AI Mode: {data.get('ai_mode')}")
    else:
        print(f"   ❌ Failed with status {response.status_code}")
        all_passed = False
except Exception as e:
    print(f"   ❌ Error: {e}")
    all_passed = False

# Test 2: URL Scan
print("\n2️⃣  URL SCAN ENDPOINT")
try:
    response = httpx.post(f"{base_url}/api/scan",
        json={"url": "https://example.com", "js_trace": ""},
        timeout=30)
    if response.status_code == 200:
        data = response.json()
        print(f"   ✅ Status: {response.status_code}")
        print(f"   URL: {data.get('url')}")
        print(f"   Verdict: {data.get('verdict')}")
        print(f"   Confidence: {data.get('confidence')}")
        print(f"   Threat Score: {data.get('threat_score')}")
        print(f"   AI Result: {data.get('ai_result', {}).get('prediction')}")
        print(f"   VT Engines: {data.get('vt_result', {}).get('total_engines', 'N/A')}")
    else:
        print(f"   ❌ Failed with status {response.status_code}")
        all_passed = False
except Exception as e:
    print(f"   ❌ Error: {e}")
    all_passed = False

# Test 3: History
print("\n3️⃣  HISTORY ENDPOINT")
try:
    response = httpx.get(f"{base_url}/api/history", timeout=10)
    if response.status_code == 200:
        data = response.json()
        print(f"   ✅ Status: {response.status_code}")
        print(f"   Total Records: {len(data)}")
        if data:
            latest = data[0]
            print(f"   Latest URL: {latest.get('url')}")
            print(f"   Latest Verdict: {latest.get('verdict')}")
    else:
        print(f"   ❌ Failed with status {response.status_code}")
        all_passed = False
except Exception as e:
    print(f"   ❌ Error: {e}")
    all_passed = False

# Test 4: Email Scan
print("\n4️⃣  EMAIL SCAN ENDPOINT")
try:
    response = httpx.post(f"{base_url}/api/scan/email",
        json={
            "sender": "test@example.com",
            "subject": "Test Email",
            "body": "This is a test email"
        },
        timeout=30)
    if response.status_code == 200:
        data = response.json()
        print(f"   ✅ Status: {response.status_code}")
        print(f"   Verdict: {data.get('verdict')}")
        print(f"   Score: {data.get('overall_score')}")
        print(f"   Explanation: {data.get('explanation', '')[:100]}")
    else:
        print(f"   ❌ Failed with status {response.status_code}")
        all_passed = False
except Exception as e:
    print(f"   ❌ Error: {e}")
    all_passed = False

# Test 5: Frontend
print("\n5️⃣  FRONTEND ACCESS")
try:
    response = httpx.get(f"{base_url}/static/index.html", timeout=5)
    if response.status_code == 200:
        print(f"   ✅ Status: {response.status_code}")
        print(f"   HTML Length: {len(response.text)} bytes")
        print(f"   Contains form: {'<form' in response.text or '<input' in response.text}")
    else:
        print(f"   ❌ Failed with status {response.status_code}")
        all_passed = False
except Exception as e:
    print(f"   ❌ Error: {e}")
    all_passed = False

# Test 6: API Documentation
print("\n6️⃣  API DOCUMENTATION")
try:
    response = httpx.get(f"{base_url}/docs", timeout=5)
    if response.status_code == 200:
        print(f"   ✅ Status: {response.status_code}")
        print(f"   Available at: http://localhost:8000/docs")
        print(f"   Interactive documentation: ✅ Available")
    else:
        print(f"   ❌ Failed with status {response.status_code}")
        all_passed = False
except Exception as e:
    print(f"   ❌ Error: {e}")
    all_passed = False

# Final Summary
print(f"\n{'='*60}")
if all_passed:
    print("✅ ALL TESTS PASSED - SYSTEM FULLY OPERATIONAL")
    print(f"{'='*60}\n")
    sys.exit(0)
else:
    print("⚠️  SOME TESTS FAILED - CHECK OUTPUT ABOVE")
    print(f"{'='*60}\n")
    sys.exit(1)
