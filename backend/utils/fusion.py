from urllib.parse import urlparse

# Trusted domain whitelist - domains that should always return SAFE
TRUSTED_DOMAINS_WHITELIST = {
    # Educational institutions (.edu, .ac.in, .org.in)
    ".edu",
    ".ac.in",
    ".lpu.in",  # ← FIXED: Now matches ums.lpu.in, portal.lpu.in, etc.
    
    # Government domains (.gov, .gov.in, .org.in)
    ".gov",
    ".gov.in",
    
    # Major trusted tech companies
    "google.com",
    "youtube.com",
    "facebook.com",
    "instagram.com",
    "twitter.com",
    "x.com",
    "linkedin.com",
    "github.com",
    "microsoft.com",
    "apple.com",
    "amazon.com",
    "stackoverflow.com",
    "wikipedia.org",
    "reddit.com",
    "medium.com",
    "notion.so",
    "figma.com",
    "netflix.com",
    "spotify.com",
    "whatsapp.com",
    "telegram.org",
    
    # Email providers
    "gmail.com",
    "outlook.com",
    "yahoo.com",
    "protonmail.com",
}

COMMON_SECOND_LEVEL_DOMAINS = {
    "ac",
    "co",
    "com",
    "edu",
    "gov",
    "mil",
    "net",
    "org",
}

COMMON_MULTI_PART_SUFFIXES = {
    "ac.in",
    "co.in",
    "com.in",
    "edu.in",
    "gov.in",
    "net.in",
    "org.in",
    "ac.uk",
    "co.uk",
    "gov.uk",
    "net.uk",
    "org.uk",
    "com.au",
    "edu.au",
    "gov.au",
    "net.au",
    "org.au",
}


def extract_root_domain(url):
    if not url:
        return ""

    try:
        normalized_url = url if "://" in url else f"http://{url}"
        parsed = urlparse(normalized_url)
        hostname = (parsed.hostname or parsed.netloc or "").lower().strip(".")

        if hostname.startswith("www."):
            hostname = hostname[4:]

        labels = [label for label in hostname.split(".") if label]
        if len(labels) <= 2:
            return hostname

        last_two_labels = ".".join(labels[-2:])
        if (
            last_two_labels in COMMON_MULTI_PART_SUFFIXES
            or (len(labels[-1]) == 2 and labels[-2] in COMMON_SECOND_LEVEL_DOMAINS)
        ):
            return ".".join(labels[-3:])

        return ".".join(labels[-2:])
    except Exception:
        return ""


def get_domain_age_days(url):
    try:
        import whois
        from datetime import datetime, time

        domain = extract_root_domain(url)
        if not domain:
            return None

        w = whois.whois(domain)
        creation = w.creation_date

        if isinstance(creation, list):
            creation = next((item for item in creation if item is not None), None)

        if creation is None:
            return None

        if not isinstance(creation, datetime) and hasattr(creation, "year"):
            creation = datetime.combine(creation, time.min)

        if isinstance(creation, datetime) and creation.tzinfo is not None:
            creation = creation.replace(tzinfo=None)

        age = (datetime.now() - creation).days
        return max(age, 0)
    except Exception:
        return None


def url_suspicion_score(url):
    score = 0
    age = get_domain_age_days(url)

    if age is not None:
        if age < 7:
            score += 50
        elif age < 30:
            score += 35
        elif age < 90:
            score += 20
        elif age > 365:
            score -= 20

    # Extract domain for additional analysis
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower().replace("www.", "")
        
        # TLD scoring - suspicious TLDs get higher scores
        if domain.endswith('.info'):
            score += 20  # Increased from current
        elif domain.endswith('.xyz'):
            score += 15
        elif domain.endswith('.online'):
            score += 15
        elif domain.endswith('.site'):
            score += 15
        elif domain.endswith('.top'):
            score += 15
        
        # Count digits in domain (excluding TLD)
        domain_without_tld = domain
        if '.' in domain_without_tld:
            domain_without_tld = domain_without_tld.rsplit('.', 1)[0]
        
        digit_count = sum(c.isdigit() for c in domain_without_tld)
        if digit_count >= 4:
            score += 30  # Increased for 4+ digits
            
    except Exception:
        pass  # Silently ignore URL parsing errors

    return score, age


def verdict_from_threat_score(threat_score):
    if threat_score == 0:
        return "SAFE"
    if threat_score <= 15:
        return "SAFE"
    if threat_score <= 35:
        return "LOW RISK"
    if threat_score <= 55:
        return "SUSPICIOUS"
    if threat_score <= 80:
        return "PHISHING"
    return "MALWARE"


def is_trusted_domain(url):
    """
    Check if URL domain is in the trusted whitelist.
    Returns True if root domain matches exactly or ends with a trusted TLD.
    """
    if not url:
        return False
    try:
        parsed = urlparse(url)
        root_domain = parsed.netloc.lower().replace("www.", "")
        if root_domain in TRUSTED_DOMAINS_WHITELIST:
            return True
        for trusted in TRUSTED_DOMAINS_WHITELIST:
            if trusted.startswith("."):
                if root_domain.endswith(trusted):
                    return True
    except Exception:
        return False
    return False


def combine(ai_result, vt_result, gsb_result, phishtank_result=None, urlscan_result=None, checkphish_result=None, url="", layer5_suspicion=0, ssl_result=None):
    # Initialize default values for variables
    malicious_signal_count = 0
    suspicious_count = 0
    total_signals = 0
    safety_score = 0.0
    url_sus_score = 0  # Renamed to avoid conflict with function

    # RULE 1: Check if URL domain is in trusted whitelist first
    if is_trusted_domain(url):
        return {
            "verdict": "SAFE",
            "threat_score": 0,
            "confidence": 1.0,
            "explanation": "Domain is on verified trusted list. No threat."
        }

    # ML prediction data
    ml_prediction = ai_result.get("prediction", "Unknown")
    ml_confidence = ai_result.get("confidence", 0.0)

    # Handle low ML confidence
    malicious_signals = sum(
        bool(result) for result in [vt_result, gsb_result, 
        phishtank_result, urlscan_result, checkphish_result]
    )
    if ml_confidence < 0.05 and malicious_signals == 0:
        return {
            "verdict": "SAFE",
            "threat_score": 0,
            "confidence": 0.95,
            "explanation": "ML model is unsure, and no malicious signals detected."
        }

    # Refine emergency guard rule to handle low-confidence cases better
    if malicious_signal_count <= 1 and ml_confidence < 0.10:
        return {
            "verdict": "SAFE",
            "threat_score": 0,
            "confidence": 0.95,
            "explanation": "ML model is unsure, and no significant malicious signals detected. Domain is likely safe."
        }

    # Ensure trusted domains are always marked as SAFE
    if is_trusted_domain(url):
        return {
            "verdict": "SAFE",
            "threat_score": 0,
            "confidence": 1.0,
            "explanation": "Domain is on verified trusted list. No threat."
        }

    # =====================================================
    # EXTRACT AND NORMALIZE DATA
    # =====================================================
    
    # Convert ML to phishing probability (0.0 = benign, 1.0 = phishing)
    if ml_prediction == "Phishing":
        ml_phishing_prob = ml_confidence
    else:  # Benign or Unknown
        ml_phishing_prob = 1.0 - ml_confidence
    
    # External signal data from VirusTotal
    total_engines = vt_result.get("total_engines", 1)
    malicious_signal_count = vt_result.get("malicious", 0)
    benign_count = vt_result.get("benign", 0)
    
    malicious_ratio = (malicious_signal_count / total_engines) if total_engines > 0 else 0
    benign_percent = (benign_count / total_engines * 100) if total_engines > 0 else 0
    malicious_percent = (malicious_signal_count / total_engines * 100) if total_engines > 0 else 0
    
    # Safety screening data
    gsb_found_threat = (gsb_result.get("is_safe") == False)
    safety_score = 0.70 if gsb_found_threat else 0.10
    
    # Additional threat intelligence data
    phishtank_found = phishtank_result.get("in_database", False) if phishtank_result else False
    urlscan_malicious = urlscan_result.get("malicious", False) if urlscan_result else False
    checkphish_malicious = checkphish_result.get("malicious", False) if checkphish_result else False
    
    # Adjust safety score based on additional sources
    if phishtank_found or urlscan_malicious or checkphish_malicious:
        safety_score = max(safety_score, 0.60)  # Increase threat score if any additional source flags it
    
    # =====================================================
    # SMART DECISION TREE (Rules in priority order)
    # =====================================================
    
    # EMERGENCY GUARD: Zero malicious signals with any reasonable ML confidence
    # If NO threat engines flagged it, it's not a threat (period)
    if malicious_signal_count == 0 and ml_confidence < 0.05:
        verdict = "SAFE"
        threat_score = 0

    # Update emergency guard rule to consider 1 malicious signal as safe
    if malicious_signal_count <= 1 and ml_confidence < 0.05:
        return {
            "verdict": "SAFE",
            "threat_score": 0,
            "confidence": 0.95,
            "explanation": "ML model is unsure, and no significant malicious signals detected."
        }

    # FIX 2: `elif` here so emergency guard verdict is never overwritten by rule 2
    # RULE 2: Both ML AND signals agree it's phishing → PHISHING
    elif ml_phishing_prob >= 0.50 and malicious_signal_count > 20:
        verdict = "PHISHING"
        threat_score = 75
    
    # RULE 3: Signals are overwhelming (>40 out of 95) → PHISHING
    elif malicious_signal_count > 40:
        verdict = "PHISHING"
        threat_score = 80
    
    # RULE 4: ML strongly says benign AND signals are low
    elif ml_prediction == "Benign" and ml_confidence >= 0.90 and malicious_signal_count <= 10:
        verdict = "SAFE"
        threat_score = 10
    
    # RULE 5: ML says benign BUT signals are medium (10-25)
    elif ml_prediction == "Benign" and ml_confidence >= 0.85 and 10 < malicious_signal_count <= 25:
        verdict = "LOW RISK"
        threat_score = 25
    
    # RULE 6: ML says benign BUT signals are high (25-40)
    elif ml_prediction == "Benign" and ml_confidence >= 0.80 and 25 < malicious_signal_count <= 40:
        verdict = "SUSPICIOUS"
        threat_score = 40
    
    # RULE 7: Weighted score fallback for everything else
    else:
        final_score = (ml_phishing_prob * 0.55 +
                       malicious_ratio * 0.30 +
                       safety_score * 0.15)
        
        if final_score < 0.20:
            verdict = "SAFE"
            threat_score = 10
        elif final_score < 0.40:
            verdict = "LOW RISK"
            threat_score = 25
        elif final_score < 0.60 and malicious_signal_count == 0:
            verdict = "SAFE"
            threat_score = 0
        elif final_score < 0.60:
            verdict = "SUSPICIOUS"
            threat_score = 40
        elif final_score < 0.80:
            verdict = "PHISHING"
            threat_score = 70
        else:
            verdict = "MALWARE"
            threat_score = 85
    
    url_score_adjustment, domain_age_days = url_suspicion_score(url)  # Fixed reference to function
    threat_score += url_score_adjustment
    
    # =====================================================
    # SSL CERTIFICATE CHECK (LAYER 6)
    # =====================================================
    ssl_adjustment = 0
    if ssl_result:
        if ssl_result.get("valid") is False:
            # SSL invalid or expired
            ssl_adjustment += 30
        elif ssl_result.get("self_signed") is True:
            # Self-signed certificate
            ssl_adjustment += 25
        
        if ssl_result.get("domain_match") is False:
            # Domain mismatch in certificate
            ssl_adjustment += 35
        
        if ssl_result.get("valid") is True and not ssl_result.get("self_signed"):
            # Valid trusted CA certificate
            ssl_adjustment -= 10
    
    threat_score += ssl_adjustment
    
    # =====================================================
    # LAYER 5: ADD ADVANCED ANALYSIS SUSPICION SCORE
    # =====================================================
    # Scale layer5_suspicion (0-140) to threat_score contribution (0-40 points max)
    if layer5_suspicion > 0:
        layer5_threat_contribution = min(40, int(layer5_suspicion / 3.5))
        threat_score += layer5_threat_contribution
    
    # Ensure score is within bounds
    threat_score = int(min(100, max(0, round(threat_score))))
    
    # Enforce minimum verdicts based on URL suspicion score
    if url_score_adjustment >= 70:
        verdict = "PHISHING"
        threat_score = max(threat_score, 70)
    elif url_score_adjustment >= 50:
        verdict = "SUSPICIOUS"
        threat_score = max(threat_score, 40)
    elif threat_score == 0:
        verdict = "SAFE"
    else:
        verdict = verdict_from_threat_score(threat_score)

    # Confidence is based on ML confidence
    confidence = ml_confidence
    
    explanation = generate_explanation(
        ai_result,
        vt_result,
        gsb_result,
        verdict,
        benign_percent,
        malicious_percent,
        domain_age_days,
        url_score_adjustment,
    )
    
    return {
        "verdict": verdict,
        "threat_score": threat_score,
        "confidence": confidence,
        "explanation": explanation,
        "domain_age": domain_age_days
    }


def generate_explanation(
    ai_result,
    vt_result,
    gsb_result,
    verdict,
    benign_percent=None,
    malicious_percent=None,
    domain_age_days=None,
    url_score_adjustment=0,
):
    malicious = vt_result.get("malicious", 0)
    total = vt_result.get("total_engines", 0)
    benign = vt_result.get("benign", 0)
    confidence = ai_result.get("confidence", 0.0)
    prediction = ai_result.get("prediction", "Unknown")

    safety_line = (
        "Web safety validation did not identify direct threat matches"
        if gsb_result.get("is_safe", True)
        else "Web safety validation identified threat indicators"
    )
    
    if benign_percent is not None and malicious_percent is not None:
        detection_line = (
            f"Threat intelligence shows {benign:.0f} benign ({benign_percent:.1f}%), "
            f"{malicious:.0f} with threat signals ({malicious_percent:.1f}%) out of {total} threat engines."
        )
    else:
        detection_line = f"{malicious}/{total} threat engines flagged threat signals."

    age_line = ""
    if domain_age_days is not None:
        if url_score_adjustment > 0:
            age_line = (
                f" Domain age is {domain_age_days} days, which increased the risk score by "
                f"{url_score_adjustment} points."
            )
        elif url_score_adjustment < 0:
            age_line = (
                f" Domain age is {domain_age_days} days, which reduced the risk score by "
                f"{abs(url_score_adjustment)} points."
            )
        else:
            age_line = f" Domain age is {domain_age_days} days."

    return (
        f"Classifier output indicates {prediction} with {confidence:.2%} confidence. "
        f"{detection_line} {safety_line}.{age_line} Final decision: {verdict}."
    )