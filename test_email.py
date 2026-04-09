import httpx
import json

response = httpx.post('http://localhost:8000/api/scan/email',
    json={
        'sender': 'suspicious@example.com',
        'subject': 'Claim your prize!',
        'body': 'Click here to verify your account'
    },
    timeout=30)
print('=== EMAIL SCAN ENDPOINT ===')
print(f'Status: {response.status_code}')
if response.status_code == 200:
    result = response.json()
    print(f"Verdict: {result.get('verdict', 'N/A')}")
    print(f"Overall Score: {result.get('overall_score', 'N/A')}")
    print(f"Explanation: {result.get('explanation', '')[:200]}")
else:
    print(result.text)
