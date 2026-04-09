import encodings.idna
import re
from typing import Dict, Optional, Set, Tuple
from urllib.parse import urlparse


from backend.utils.email_utils import is_lookalike_domain

SHORTENER_DOMAINS = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "ow.ly",
    "goo.gl",
    "rb.gy",
}

SUSPICIOUS_TLDS = {
    "info",
    "xyz",
    "click",
    "top",
    "pw",
    "tk",
    "ml",
    "ga",
    "cf",
    "gq",
    "buzz",
    "icu",
    "monster",
    "rest",
    "live",
}

SCRIPT_RANGES = {
    "Latin": (
        (0x0041, 0x005A),
        (0x0061, 0x007A),
        (0x00C0, 0x00FF),
        (0x0100, 0x024F),
        (0x1E00, 0x1EFF),
        (0x2C60, 0x2C7F),
        (0xA720, 0xA7FF),
    ),
    "Cyrillic": (
        (0x0400, 0x04FF),
        (0x0500, 0x052F),
        (0x1C80, 0x1C8F),
        (0x2DE0, 0x2DFF),
        (0xA640, 0xA69F),
    ),
    "Greek": (
        (0x0370, 0x03FF),
        (0x1F00, 0x1FFF),
    ),
    "Arabic": (
        (0x0600, 0x06FF),
        (0x0750, 0x077F),
        (0x08A0, 0x08FF),
        (0xFB50, 0xFDFF),
        (0xFE70, 0xFEFF),
    ),
    "Devanagari": (
        (0x0900, 0x097F),
        (0xA8E0, 0xA8FF),
    ),
    "Han": (
        (0x3400, 0x4DBF),
        (0x4E00, 0x9FFF),
        (0xF900, 0xFAFF),
        (0x20000, 0x2A6DF),
        (0x2A700, 0x2B73F),
        (0x2B740, 0x2B81F),
        (0x2B820, 0x2CEAF),
        (0x2F800, 0x2FA1F),
    ),
    "Hangul": (
        (0x1100, 0x11FF),
        (0x3130, 0x318F),
        (0xA960, 0xA97F),
        (0xAC00, 0xD7AF),
        (0xD7B0, 0xD7FF),
    ),
}

_HEURISTIC_PATCHED = False


def normalize_url(url: str) -> str:
    if not url.startswith(("http://", "https://")):
        url = "http://" + url
    parsed = urlparse(url)
    return parsed.geturl()


def _normalize_hostname(hostname: str) -> str:
    return (hostname or "").strip().lower().rstrip(".")


def decode_idna_hostname(hostname: str) -> Tuple[str, bool]:
    normalized_hostname = _normalize_hostname(hostname)
    if not normalized_hostname:
        return "", False

    labels = [label for label in normalized_hostname.split(".") if label]
    decoded_labels = []
    punycode_detected = False

    for label in labels:
        if label.startswith("xn--"):
            punycode_detected = True
            try:
                decoded_labels.append(encodings.idna.ToUnicode(label))
            except UnicodeError:
                decoded_labels.append(label)
        else:
            decoded_labels.append(label)

    return ".".join(decoded_labels), punycode_detected


def _get_char_script(char: str) -> Optional[str]:
    codepoint = ord(char)
    for script_name, ranges in SCRIPT_RANGES.items():
        for start, end in ranges:
            if start <= codepoint <= end:
                return script_name
    return None


def _label_scripts(label: str) -> Set[str]:
    scripts = set()
    for char in label:
        script = _get_char_script(char)
        if script is not None:
            scripts.add(script)
    return scripts


def _has_mixed_script_homograph(decoded_hostname: str) -> bool:
    labels = [label for label in decoded_hostname.split(".") if label]
    for label in labels:
        scripts = _label_scripts(label)
        if "Latin" in scripts and "Cyrillic" in scripts:
            return True
    return False


def get_url_flags(url: str) -> Dict[str, bool]:
    normalized_url = normalize_url(url)
    parsed = urlparse(normalized_url)
    hostname = _normalize_hostname(parsed.hostname or "")
    decoded_hostname, punycode_detected = decode_idna_hostname(hostname)

    shortener_detected = hostname in SHORTENER_DOMAINS or any(
        hostname.endswith("." + shortener_domain) for shortener_domain in SHORTENER_DOMAINS
    )

    return {
        "punycode": punycode_detected,
        "homograph": _has_mixed_script_homograph(decoded_hostname),
        "shortener": shortener_detected,
    }


def _patch_heuristic_predict() -> None:
    global _HEURISTIC_PATCHED
    if _HEURISTIC_PATCHED:
        return

    try:
        from backend.services import model_service as model_service
    except Exception:
        return

    def _enhanced_heuristic_predict(url: str, js_trace: str = "") -> Dict:
        parsed = urlparse(normalize_url(url))
        hostname = (parsed.hostname or "").lower()
        path = (parsed.path or "").lower()
        lowered_url = url.lower()
        lowered_js = (js_trace or "").lower()
        url_flags = get_url_flags(url)

        score = 0.05
        suspicious_terms = [
            "login",
            "verify",
            "secure",
            "account",
            "update",
            "password",
            "wallet",
            "bank",
            "signin",
            "confirm",
        ]
        risky_js_terms = ["eval(", "document.cookie", "fromcharcode", "atob(", "fetch(", "xmlhttprequest"]

        if parsed.scheme != "https":
            score += 0.1
        if model_service._is_ipv4_host(hostname):
            score += 0.25

        special_char_count = sum(url.count(c) for c in ["@", "-", "_", "~"])
        if special_char_count >= 3:
            score += 0.15
        if "@" in url:
            score += 0.4

        if url_flags["punycode"]:
            score += 0.15
        if url_flags["homograph"]:
            score += 0.2
        if url_flags["shortener"]:
            score += 0.1
        if len(url) > 90:
            score += 0.1
        if hostname.count(".") >= 3:
            score += 0.1

        # Random numbers in domain
        if re.search(r"\d{4,}", hostname):
            score += 0.25
        if re.match(r"^[a-zA-Z]+\d+$", hostname.split(".")[0]):
            score += 0.2

        # Suspicious TLDs
        host_tld = hostname.split(".")[-1] if "." in hostname else ""
        if host_tld in SUSPICIOUS_TLDS:
            score += 0.25

        # Lookalike brand detection
        known_brands = ["google", "facebook", "apple", "amazon", "microsoft", "paypal", "netflix", "dropbox"]
        is_lookalike, best_brand, dist = is_lookalike_domain(hostname, known_brands)
        if is_lookalike:
            score += 0.3

        if any(term in lowered_url for term in suspicious_terms):
            score += 0.25
        if any(term in path for term in suspicious_terms):
            score += 0.1
        if any(term in lowered_js for term in risky_js_terms):
            score += 0.25

        score = max(0.0, min(0.98, score))

        if score >= 0.75:
            prediction = "Malware"
            probabilities = {
                "Benign": max(0.01, 1 - score - 0.15),
                "Phishing": max(0.05, 0.2),
                "Malware": score,
            }
        elif score >= 0.4:
            prediction = "Phishing"
            phishing_prob = min(0.95, max(0.45, score))
            benign_prob = max(0.02, 1 - phishing_prob - 0.08)
            probabilities = {
                "Benign": benign_prob,
                "Phishing": phishing_prob,
                "Malware": max(0.03, 1 - benign_prob - phishing_prob),
            }
        else:
            benign_prob = min(0.96, max(0.55, 1 - score))
            probabilities = {
                "Benign": benign_prob,
                "Phishing": max(0.03, score * 0.75),
                "Malware": max(0.01, score * 0.25),
            }
            prediction = "Benign"

        total = sum(probabilities.values())
        normalized = {label: value / total for label, value in probabilities.items()}

        return {
            "prediction": prediction,
            "probabilities": normalized,
            "confidence": float(normalized[prediction]),
            "mode": "heuristic",
            "attention_weights": [],
            "url_flags": url_flags,
        }

    model_service._heuristic_predict = _enhanced_heuristic_predict
    _HEURISTIC_PATCHED = True


_patch_heuristic_predict()
