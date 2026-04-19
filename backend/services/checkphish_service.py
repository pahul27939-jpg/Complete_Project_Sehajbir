import os

import httpx

CHECKPHISH_API_KEY = os.environ.get("CHECKPHISH_API_KEY", "")
API_URL = "https://developers.checkphish.ai/api/neo/scan"


async def check(url: str) -> dict:
    if not CHECKPHISH_API_KEY:
        return {
            "status": "not_configured",
            "malicious": False,
            "score": 0,
            "message": "Set CHECKPHISH_API_KEY to enable this module",
        }

    payload = {
        "urlInfo": {
            "url": url,
        }
    }
    headers = {
        "Authorization": CHECKPHISH_API_KEY,
        "Content-Type": "application/json",
    }

    # Immediate flagging for specific keywords
    suspicious_keywords = [
        # Original
        "wixstudio", "allegrolokalnie",

        # Free/cheap site builders abused by phishers
        "wixsite", "weebly", "webflow", "glitch.me", "netlify.app",
        "github.io", "pages.dev", "web.app", "firebaseapp.com",
        "vercel.app", "render.com", "onrender.com", "railway.app",
        "pythonanywhere.com", "000webhostapp.com", "byethost",
        "infinityfree", "epizy.com", "atspace.com",

        # URL shorteners (used to mask destination)
        "bit.ly", "tinyurl", "t.co", "ow.ly", "rebrand.ly",
        "cutt.ly", "shorte.st", "tiny.cc", "is.gd", "v.gd",
        "buff.ly", "su.pr", "bl.ink", "lnkd.in",

        # Typosquatting / brand impersonation patterns
        "paypa1", "paypai", "g00gle", "micros0ft", "arnazon",
        "faceb00k", "lnstagram", "twltter", "linkedln",
        "netfl1x", "appleid-", "apple-id", "icloud-",
        "secure-paypal", "paypal-secure", "signin-google",
        "accounts-google", "google-accounts", "support-microsoft",
        "microsoft-support", "amazon-security", "amazon-update",

        # Phishing subdomain/path patterns
        "login-", "-login", "secure-", "-secure", "verify-",
        "-verify", "account-", "-account", "update-", "-update",
        "confirm-", "-confirm", "signin-", "-signin", "auth-",
        "-suspended", "unlock-", "recover-", "-recovery",
        "billing-", "-billing", "payment-", "-payment",

        # Suspicious TLDs commonly abused
        ".xyz", ".top", ".club", ".icu", ".buzz",
        ".gq", ".ml", ".cf", ".tk", ".ga",
        ".work", ".loan", ".click", ".link", ".win",
        ".download", ".stream", ".racing", ".accountant",

        # Common phishing path keywords
        "/wp-login", "/wp-admin", "/.well-known/",
        "/phpmyadmin", "/admin/login", "/panel/login",

        # Credential harvesting / scam lures
        "free-iphone", "free-gift", "you-won", "winner-",
        "claim-prize", "lucky-draw", "congratulation",
        "bank-alert", "kyc-update", "aadhar-update",
        "pan-update", "eway-bill", "gst-refund",

        # Indian-specific phishing lures
        "sbi-", "-sbi", "hdfc-", "-hdfc", "icici-",
        "paytm-", "-paytm", "phonepe-", "upi-verify",
        "npci-", "uidai-", "irctc-", "epfo-",
        "income-tax-refund", "pm-kisan", "ration-card",

        # Crypto / financial scam keywords
        "crypto-bonus", "bitcoin-", "binance-", "metamask-",
        "wallet-connect", "nft-claim", "airdrop-",
    ]

    # Add logging to debug suspicious keyword matching
    print(f"Checking URL for suspicious keywords: {url}")
    if any(keyword in url.lower() for keyword in suspicious_keywords):
        print(f"URL flagged as suspicious: {url}")
        return {
            "status": "ok",
            "scan_id": None,
            "malicious": True,
            "score": 100,
            "disposition": "suspicious",
            "confidence": "high",
            "message": "URL flagged due to suspicious keywords.",
        }

    try:
        async with httpx.AsyncClient(timeout=25) as client:
            response = await client.post(API_URL, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        disposition = str(data.get("disposition", "")).lower()
        score = int(data.get("score", 0) or 0)

        return {
            "status": "ok",
            "scan_id": data.get("jobID") or data.get("scan_id"),
            "malicious": disposition in {"phishing", "malicious", "suspicious"} or score >= 70,
            "score": score,
            "disposition": data.get("disposition", "unknown"),
            "confidence": data.get("confidence"),
        }
    except Exception as exc:
        return {
            "status": "unavailable",
            "malicious": False,
            "score": 0,
            "error": str(exc),
        }