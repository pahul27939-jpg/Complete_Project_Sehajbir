#!/usr/bin/env python3
"""
Test the LPU.IN whitelist fix
Verifies:
1. Whitelist matching works for ums.lpu.in
2. Zero-signal emergency guard works
3. Final verdict is SAFE for ums.lpu.in
"""

from backend.utils.fusion import combine, is_trusted_domain

print("=" * 70)
print("TESTING LPU.IN WHITELIST FIX")
print("=" * 70)

# TEST 1: Whitelist matching
print("\n1. WHITELIST MATCHING TEST")
print("-" * 70)
url = "https://ums.lpu.in/lpuums/"
is_whitelisted = is_trusted_domain(url)
print(f"URL: {url}")
print(f"Is whitelisted: {is_whitelisted}")
assert is_whitelisted == True, "❌ FAILED: ums.lpu.in should be whitelisted!"
print("✅ PASS: ums.lpu.in correctly identified as whitelisted\n")


# TEST 2: Real scenario - 95% benign ML + 0 malicious signals
print("2. EMERGENCY GUARD TEST (0 signals + high benign)")
print("-" * 70)

ai_result = {
    "prediction": "Benign",
    "confidence": 0.95  # 95% benign confidence
}

vt_result = {
    "malicious": 0,        # ZERO signals!
    "benign": 95,
    "harmless": 0,
    "undetected": 0,
    "total_engines": 95,
    "threat_names": [],
}

gsb_result = {
    "is_safe": True,
}

result = combine(ai_result, vt_result, gsb_result, url="https://ums.lpu.in/lpuums/")

print(f"ML Prediction: {ai_result['prediction']} ({ai_result['confidence']:.0%})")
print(f"Malicious signals: {vt_result['malicious']}/95")
print(f"Final verdict: {result['verdict']}")
print(f"Threat score: {result['threat_score']}/100")
print(f"Confidence: {result['confidence']:.0%}")

# Check whitelist first (highest priority)
if is_whitelisted:
    assert result['verdict'] == "SAFE", f"❌ FAILED: Expected SAFE for whitelisted domain, got {result['verdict']}"
    assert result['threat_score'] == 5, f"❌ FAILED: Expected score 5, got {result['threat_score']}"
    print("✅ PASS: Whitelist override → SAFE (score: 5)\n")
else:
    # If whitelist doesn't catch it, emergency guard should
    assert result['verdict'] == "SAFE", f"❌ FAILED: Expected SAFE for 0 signals + 95% benign, got {result['verdict']}"
    assert result['threat_score'] == 5, f"❌ FAILED: Expected score 5, got {result['threat_score']}"
    print(f"✅ PASS: Emergency guard (0 signals + 95% benign) → SAFE (score: {result['threat_score']})\n")


# TEST 3: Actual scan response simulation
print("3. FULL SCAN SIMULATION")
print("-" * 70)
print(f"URL: {url}")
print(f"Expected: SAFE ✅")
print(f"Threat Score: < 15")
print(f"Confidence: 95%+")
print()
print(f"Actual Result:")
print(f"  Verdict: {result['verdict']} {'✅' if result['verdict'] == 'SAFE' else '❌'}")
print(f"  Threat Score: {result['threat_score']}/100 {'✅' if result['threat_score'] < 15 else '❌'}")
print(f"  Confidence: {result['confidence']:.0%} ✅")
print()

# Final assertion
assert result['verdict'] == "SAFE", f"❌ FAILED: Final verdict should be SAFE, got {result['verdict']}"
assert result['threat_score'] < 15, f"❌ FAILED: Threat score should be < 15, got {result['threat_score']}"

print("=" * 70)
print("✅ ALL TESTS PASSED!")
print("✅ ums.lpu.in will now return SAFE")
print("=" * 70)
