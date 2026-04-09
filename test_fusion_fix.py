"""
Test fusion.py fix for handling both scenarios:
1. Safe sites wrongly flagged as SUSPICIOUS
2. Real phishing links must still be caught
"""

from backend.utils.fusion import combine

print("=" * 80)
print("TESTING SMART FUSION LOGIC - Both Ways")
print("=" * 80)

# ============================================================================
# TEST CASE 1: Safe site wrongly flagged (MUST FIX)
# ============================================================================
print("\n" + "=" * 80)
print("TEST CASE 1: Safe site wrongly flagged as SUSPICIOUS")
print("URL: b1.aqblgl4.vu/veri/webmail")
print("=" * 80)

ai_result_1 = {
    "prediction": "Benign",
    "confidence": 0.95
}

vt_result_1 = {
    "total_engines": 95,
    "malicious": 19,
    "benign": 76
}

gsb_result_1 = {
    "is_safe": False  # Threat detected
}

result_1 = combine(ai_result_1, vt_result_1, gsb_result_1, url="https://b1.aqblgl4.vu/veri/webmail/")

print(f"\nML prediction: {ai_result_1['prediction']} ({ai_result_1['confidence']:.0%})")
print(f"VT signals: {vt_result_1['benign']} benign, {vt_result_1['malicious']} malicious/{vt_result_1['total_engines']} total")
print(f"GSB result: Threat detected")

print(f"\n✓ RESULT:")
print(f"  Badge: {result_1['verdict']}")
print(f"  Threat Score: {result_1['threat_score']}/100")
print(f"  Confidence: {result_1['confidence']:.2%}")
print(f"  Explanation: {result_1['explanation']}")

print(f"\n✓ EXPECTED: LOW RISK 🟡 (not SUSPICIOUS)")
if result_1['verdict'] == "LOW RISK":
    print("✅ PASS - Fixed! No longer shows SUSPICIOUS")
else:
    print(f"❌ FAIL - Still showing {result_1['verdict']}")

# ============================================================================
# TEST CASE 2: Real phishing must still be caught
# ============================================================================
print("\n" + "=" * 80)
print("TEST CASE 2: Real phishing must still be caught")
print("=" * 80)

ai_result_2 = {
    "prediction": "Phishing",
    "confidence": 0.80
}

vt_result_2 = {
    "total_engines": 95,
    "malicious": 60,
    "benign": 35
}

gsb_result_2 = {
    "is_safe": False  # Threat detected
}

result_2 = combine(ai_result_2, vt_result_2, gsb_result_2, url="https://phishing-site.com/fake-login")

print(f"\nML prediction: {ai_result_2['prediction']} ({ai_result_2['confidence']:.0%})")
print(f"VT signals: {vt_result_2['benign']} benign, {vt_result_2['malicious']} malicious/{vt_result_2['total_engines']} total")
print(f"GSB result: Threat detected")

print(f"\n✓ RESULT:")
print(f"  Badge: {result_2['verdict']}")
print(f"  Threat Score: {result_2['threat_score']}/100")
print(f"  Confidence: {result_2['confidence']:.2%}")
print(f"  Explanation: {result_2['explanation']}")

print(f"\n✓ EXPECTED: PHISHING 🚨")
if result_2['verdict'] == "PHISHING":
    print("✅ PASS - Real phishing caught correctly")
else:
    print(f"❌ FAIL - Expected PHISHING but got {result_2['verdict']}")

# ============================================================================
# TEST CASE 3: ML says benign but signals are overwhelming
# ============================================================================
print("\n" + "=" * 80)
print("TEST CASE 3: ML says benign but signals are overwhelming")
print("=" * 80)

ai_result_3 = {
    "prediction": "Benign",
    "confidence": 0.70
}

vt_result_3 = {
    "total_engines": 95,
    "malicious": 45,
    "benign": 50
}

gsb_result_3 = {
    "is_safe": False  # Threat detected
}

result_3 = combine(ai_result_3, vt_result_3, gsb_result_3, url="https://suspicious-domain.io/phishing-link")

print(f"\nML prediction: {ai_result_3['prediction']} ({ai_result_3['confidence']:.0%})")
print(f"VT signals: {vt_result_3['benign']} benign, {vt_result_3['malicious']} malicious/{vt_result_3['total_engines']} total")
print(f"GSB result: Threat detected")

print(f"\n✓ RESULT:")
print(f"  Badge: {result_3['verdict']}")
print(f"  Threat Score: {result_3['threat_score']}/100")
print(f"  Confidence: {result_3['confidence']:.2%}")
print(f"  Explanation: {result_3['explanation']}")

print(f"\n✓ EXPECTED: PHISHING 🚨 (signals override ML)")
if result_3['verdict'] == "PHISHING":
    print("✅ PASS - Overwhelming signals caught as PHISHING despite benign ML")
else:
    print(f"❌ FAIL - Expected PHISHING but got {result_3['verdict']}")

# ============================================================================
# TEST CASE 4: Trusted domain (whitelist)
# ============================================================================
print("\n" + "=" * 80)
print("TEST CASE 4: Trusted domain (whitelist)")
print("=" * 80)

ai_result_4 = {
    "prediction": "Benign",
    "confidence": 0.99
}

vt_result_4 = {
    "total_engines": 95,
    "malicious": 0,
    "benign": 95
}

gsb_result_4 = {
    "is_safe": True  # No threat
}

result_4 = combine(ai_result_4, vt_result_4, gsb_result_4, url="https://youtube.com/watch?v=xyz")

print(f"\nML prediction: {ai_result_4['prediction']} ({ai_result_4['confidence']:.0%})")
print(f"VT signals: {vt_result_4['benign']} benign, {vt_result_4['malicious']} malicious/{vt_result_4['total_engines']} total")
print(f"GSB result: No threat")
print(f"Domain: youtube.com (in TRUSTED_DOMAINS_WHITELIST)")

print(f"\n✓ RESULT:")
print(f"  Badge: {result_4['verdict']}")
print(f"  Threat Score: {result_4['threat_score']}/100")
print(f"  Confidence: {result_4['confidence']:.2%}")
print(f"  Explanation: {result_4['explanation']}")

print(f"\n✓ EXPECTED: SAFE ✅ (whitelist)")
if result_4['verdict'] == "SAFE":
    print("✅ PASS - Trusted domain returns SAFE")
else:
    print(f"❌ FAIL - Expected SAFE but got {result_4['verdict']}")

# ============================================================================
# SUMMARY
# ============================================================================
print("\n" + "=" * 80)
print("SUMMARY")
print("=" * 80)

all_tests = [
    ("Case 1: Safe site not falsely flagged", result_1['verdict'] == "LOW RISK"),
    ("Case 2: Real phishing still caught", result_2['verdict'] == "PHISHING"),
    ("Case 3: Overwhelming signals override ML", result_3['verdict'] == "PHISHING"),
    ("Case 4: Trusted domain returns SAFE", result_4['verdict'] == "SAFE"),
]

passed = sum(1 for _, result in all_tests if result)
total = len(all_tests)

for test_name, result in all_tests:
    status = "✅ PASS" if result else "❌ FAIL"
    print(f"{status}: {test_name}")

print(f"\nTotal: {passed}/{total} tests passed")

if passed == total:
    print("\n🎉 ALL TESTS PASSED - Fusion logic works both ways!")
else:
    print(f"\n⚠️  {total - passed} test(s) failed - fix needed")

print("=" * 80)
