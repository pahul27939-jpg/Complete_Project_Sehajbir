from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, List
from datetime import datetime
import asyncio
from slowapi import Limiter
from slowapi.util import get_remote_address
import sqlite3
import json
import os
import httpx
from bs4 import BeautifulSoup
from urllib.parse import urlparse
import ssl
import socket

from backend.services.model_service import get_shap_explanation, predict
from backend.services.virustotal_service import scan as vt_scan
from backend.services.google_sb_service import check as gsb_check
from backend.services.phishtank_service import check as phishtank_check
from backend.services.urlscan_service import check as urlscan_check
from backend.services.checkphish_service import check as checkphish_check
from backend.utils.fusion import combine
from backend.utils.url_utils import normalize_url
from backend.routes.history import save_scan

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)

# =====================================================
# SSL CERTIFICATE VALIDATION (LAYER 6)
# =====================================================

async def check_ssl_certificate(domain):
    """
    Check SSL certificate validity, expiration, and domain match.
    Returns dict with validation results.
    """
    try:
        context = ssl.create_default_context()
        conn = context.wrap_socket(
            socket.socket(socket.AF_INET),
            server_hostname=domain
        )
        conn.settimeout(3.0)
        conn.connect((domain, 443))
        cert = conn.getpeercert()
        conn.close()
        
        if cert:
            issuer = {k: v for x in cert.get('issuer', []) for k, v in x}
            subject = {k: v for x in cert.get('subject', []) for k, v in x}
            issued_to = subject.get('commonName', '')
            issued_by = issuer.get('organizationName', '')
            self_signed = issued_to == issued_by
            domain_match = domain in issued_to or domain in [altname[1] for altname in cert.get('subjectAltName', []) if isinstance(altname, tuple)]
        else:
            return {"valid": None, "self_signed": False, "domain_match": False, "error": "No certificate found"}

        # Initialize concurrent task results
        vt_result = {}
        gsb_result = {}
        phishtank_result = {}
        urlscan_result = {}
        checkphish_result = {}
        ssl_result = {"valid": None}

        return {
            "valid": True,
            "self_signed": self_signed,
            "domain_match": domain_match,
            "issuer": issued_by
        }
    except ssl.SSLError as e:
        return {"valid": False, "self_signed": True, "domain_match": False, "error": str(e)}
    except socket.timeout:
        return {"valid": None, "self_signed": False, "domain_match": False, "error": "timeout"}
    except Exception as e:
        return {"valid": None, "self_signed": False, "domain_match": False, "error": str(e)}

# =====================================================
# LAYER 5: ADVANCED PAGE ANALYSIS
# =====================================================

async def fetch_page_title(url):
    """Fetch page title from URL"""
    try:
        async with httpx.AsyncClient(timeout=5) as c:
            r = await c.get(url, follow_redirects=True)
            soup = BeautifulSoup(r.text, 'html.parser')
            return soup.title.string if soup.title else ""
    except:
        return ""

async def fetch_page_html(url):
    """Fetch page HTML for analysis"""
    try:
        async with httpx.AsyncClient(timeout=5) as c:
            r = await c.get(url, follow_redirects=True)
            return r.text
    except:
        return ""

async def brand_impersonation_check(html, url):
    """
    Check if page impersonates known brands
    Returns suspicion score increment
    """
    suspicion_increment = 0
    try:
        html_lower = html.lower()
        url_lower = url.lower()
        url_domain = urlparse(url).netloc.lower()
        
        brands = ['paypal', 'amazon', 'apple', 'microsoft', 'google', 'facebook', 'netflix', 'bank', 'credit']
        
        for brand in brands:
            if brand in html_lower and brand not in url_domain:
                suspicion_increment += 45
                break
    except:
        pass
    
    return suspicion_increment

async def login_form_detection(html, url):
    """
    Skip Layer 5 analysis for trusted domains
    """
    trusted_domains = ['youtube.com', 'paypal.com']
    domain = urlparse(url).netloc.lower()

    if domain in trusted_domains:
        return 0  # Skip analysis for trusted domains

    # Existing login form detection logic
    suspicion_increment = 0
    try:
        if '<form' in html.lower():
            suspicion_increment += 20
    except:
        pass

    return suspicion_increment

async def page_title_domain_mismatch_check(page_title, url):
    """
    Check if page title brand doesn't match URL domain
    Returns suspicion score increment
    """
    suspicion_increment = 0
    try:
        if not page_title:
            return 0
        
        title_lower = page_title.lower()
        url_domain = urlparse(url).netloc.lower()
        
        brands = ['paypal', 'amazon', 'apple', 'microsoft', 'google', 'facebook', 'netflix', 'bank', 'credit']
        
        for brand in brands:
            if brand in title_lower and brand not in url_domain:
                suspicion_increment += 40
                break
    except:
        pass
    
    return suspicion_increment

# Cache database setup
CACHE_DB = "scan_cache.db"

def _init_cache_db():
    """Initialize cache database if it doesn't exist"""
    conn = sqlite3.connect(CACHE_DB)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS scan_cache (
            url TEXT PRIMARY KEY,
            result TEXT,
            timestamp REAL
        )
    ''')
    conn.commit()
    conn.close()

def _get_cached_result(url: str) -> Optional[Dict]:
    """Get cached scan result for URL"""
    try:
        conn = sqlite3.connect(CACHE_DB)
        cursor = conn.cursor()
        cursor.execute('SELECT result, timestamp FROM scan_cache WHERE url = ?', (url,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            result_json, timestamp = row
            # Cache for 1 hour (3600 seconds)
            if datetime.now().timestamp() - timestamp < 3600:
                return json.loads(result_json)
            else:
                # Expired, remove from cache
                _remove_cached_result(url)
        return None
    except Exception:
        return None

def _set_cached_result(url: str, result: Dict):
    """Cache scan result for URL"""
    try:
        conn = sqlite3.connect(CACHE_DB)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO scan_cache (url, result, timestamp)
            VALUES (?, ?, ?)
        ''', (url, json.dumps(result), datetime.now().timestamp()))
        conn.commit()
        conn.close()
    except Exception:
        pass  # Silently fail if caching fails

def _remove_cached_result(url: str):
    """Remove cached result for URL"""
    try:
        conn = sqlite3.connect(CACHE_DB)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM scan_cache WHERE url = ?', (url,))
        conn.commit()
        conn.close()
    except Exception:
        pass

# Initialize cache database
_init_cache_db()

class ScanRequest(BaseModel):
    url: str
    js_trace: Optional[str] = ""
    include_explanation: Optional[bool] = False

class ScanResponse(BaseModel):
    url: str
    verdict: str
    confidence: float
    threat_score: int
    ai_result: Dict
    vt_result: Dict
    gsb_result: Dict
    phishtank_result: Dict
    urlscan_result: Dict
    checkphish_result: Dict
    fusion_explanation: str
    layer5_result: Optional[Dict] = None
    explanation: Optional[Dict[str, float]] = None
    screenshot_url: Optional[str] = None
    domain_age: Optional[int] = None
    ssl_result: Optional[Dict] = None
    timestamp: str

class BatchScanRequest(BaseModel):
    urls: List[str]
    js_trace: Optional[str] = ""
    include_explanation: Optional[bool] = False

class BatchScanResponse(BaseModel):
    results: List[ScanResponse]
    total_urls: int
    processed_urls: int
    timestamp: str

@router.post("/scan", response_model=ScanResponse, response_model_exclude_none=True)
async def scan_url(request: ScanRequest):
    try:
        # Validate and normalize URL
        normalized_url = normalize_url(request.url)
        
        # Check cache first
        cached_result = _get_cached_result(normalized_url)
        if cached_result:
            return ScanResponse(**cached_result)
        
        # Run AI model
        ai_result = predict(normalized_url, request.js_trace or "")
        explanation = (
            get_shap_explanation(normalized_url, request.js_trace or "")
            if request.include_explanation
            else None
        )
        
        # Run external checks concurrently (Layers 1-4) + Layer 5 Advanced Analysis + SSL Check
        concurrent_results = await asyncio.gather(
            vt_scan(normalized_url),
            gsb_check(normalized_url),
            phishtank_check(normalized_url),
            urlscan_check(normalized_url),
            checkphish_check(normalized_url),
            fetch_page_title(normalized_url),
            fetch_page_html(normalized_url),
            check_ssl_certificate(urlparse(normalized_url).netloc),
            return_exceptions=True,
        )

        # Assign default values to concurrent task results
        vt_result, gsb_result, phishtank_result, urlscan_result, checkphish_result, page_title, page_html, ssl_result = await asyncio.gather(
            vt_scan(normalized_url),
            gsb_check(normalized_url),
            phishtank_check(normalized_url),
            urlscan_check(normalized_url),
            checkphish_check(normalized_url),
            fetch_page_title(normalized_url),
            fetch_page_html(normalized_url),
            check_ssl_certificate(urlparse(normalized_url).netloc),
            return_exceptions=True,
        )

        # Validate concurrent task results
        vt_result = vt_result if isinstance(vt_result, dict) else {}
        gsb_result = gsb_result if isinstance(gsb_result, dict) else {}
        phishtank_result = phishtank_result if isinstance(phishtank_result, dict) else {}
        urlscan_result = urlscan_result if isinstance(urlscan_result, dict) else {}
        checkphish_result = checkphish_result if isinstance(checkphish_result, dict) else {}
        ssl_result = ssl_result if isinstance(ssl_result, dict) else {"valid": None}

        # Handle potential None or invalid results
        screenshot_url = urlscan_result.get("screenshot_url") if isinstance(urlscan_result, dict) else None

        # Handle exceptions (same logic as single scan)
        if isinstance(vt_result, Exception):
            vt_result = {
                "malicious": 0,
                "suspicious": 0,
                "harmless": 0,
                "undetected": 0,
                "total_engines": 0,
                "scan_url": "",
                "threat_names": [],
                "status": "unavailable",
                "error": str(vt_result),
            }
        if isinstance(gsb_result, Exception):
            gsb_result = {
                "is_safe": True,
                "threat_types": [],
                "platform_types": [],
                "status": "unavailable",
                "error": str(gsb_result),
            }
        if isinstance(phishtank_result, Exception):
            phishtank_result = {
                "status": "unavailable",
                "in_database": False,
                "is_phish": False,
                "verified": False,
                "error": str(phishtank_result),
            }
        if isinstance(urlscan_result, Exception):
            urlscan_result = {
                "status": "unavailable",
                "found": False,
                "malicious": False,
                "score": 0,
                "error": str(urlscan_result),
                "report_url": "",
            }
        if isinstance(checkphish_result, Exception):
            checkphish_result = {
                "status": "unavailable",
                "malicious": False,
                "score": 0,
                "error": str(checkphish_result),
            }
        
        # =====================================================
        # LAYER 5: ADVANCED PAGE ANALYSIS
        # =====================================================
        layer5_result = {
            "page_title": page_title if not isinstance(page_title, Exception) else "",
            "login_form_suspicion": 0,
            "brand_impersonation_suspicion": 0,
            "title_domain_mismatch_suspicion": 0,
            "total_layer5_suspicion": 0,
        }
        
        if not isinstance(page_html, Exception) and page_html:
            # Run Layer 5 analyses sequentially
            layer5_result["login_form_suspicion"] = await login_form_detection(page_html, normalized_url)
            layer5_result["brand_impersonation_suspicion"] = await brand_impersonation_check(page_html, normalized_url)
            
            if not isinstance(page_title, Exception) and page_title:
                layer5_result["title_domain_mismatch_suspicion"] = await page_title_domain_mismatch_check(page_title, normalized_url)
        
        layer5_result["total_layer5_suspicion"] = (
            layer5_result["login_form_suspicion"] +
            layer5_result["brand_impersonation_suspicion"] +
            layer5_result["title_domain_mismatch_suspicion"]
        )
        
        # Handle SSL result if exception
        if isinstance(ssl_result, Exception):
            ssl_result = {"valid": None, "self_signed": False, "domain_match": False, "error": str(ssl_result)}
        
        # Fuse results with Layer 5 and SSL scoring
        fused = combine(
            ai_result, vt_result, gsb_result, phishtank_result, urlscan_result, checkphish_result,
            url=normalized_url,
            layer5_suspicion=layer5_result["total_layer5_suspicion"],
            ssl_result=ssl_result
        )
        
        # Create response
        response = ScanResponse(
            url=normalized_url,
            verdict=fused["verdict"],
            confidence=fused["confidence"],
            threat_score=fused["threat_score"],
            ai_result=ai_result,
            vt_result=vt_result,
            gsb_result=gsb_result,
            phishtank_result=phishtank_result,
            urlscan_result=urlscan_result,
            checkphish_result=checkphish_result,
            fusion_explanation=fused["explanation"],
            layer5_result=layer5_result,
            explanation=explanation,
            screenshot_url=screenshot_url,
            domain_age=fused.get("domain_age") or 0,
            ssl_result=ssl_result,
            timestamp=datetime.utcnow().isoformat()
        )
        
        # Cache the result
        _set_cached_result(normalized_url, response.dict())
        
        # Save to history
        save_scan({**response.dict(), "scan_type": "url"})
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/batch-scan", response_model=BatchScanResponse, response_model_exclude_none=True)
async def batch_scan_urls(request: BatchScanRequest):
    try:
        # Limit to 10 URLs max
        urls_to_scan = request.urls[:10]
        
        async def scan_single_url(url: str) -> ScanResponse:
            try:
                # Validate and normalize URL
                normalized_url = normalize_url(url)
                
                # Check cache first
                cached_result = _get_cached_result(normalized_url)
                if cached_result:
                    return ScanResponse(**cached_result)
                
                # Run AI model
                ai_result = predict(normalized_url, request.js_trace or "")
                explanation = (
                    get_shap_explanation(normalized_url, request.js_trace or "")
                    if request.include_explanation
                    else None
                )
                
                # Run external checks concurrently
                external_results = await asyncio.gather(
                    vt_scan(normalized_url),
                    gsb_check(normalized_url),
                    phishtank_check(normalized_url),
                    urlscan_check(normalized_url),
                    checkphish_check(normalized_url),
                    fetch_page_title(normalized_url),
                    fetch_page_html(normalized_url),
                    check_ssl_certificate(urlparse(normalized_url).netloc),
                    return_exceptions=True,
                )

                vt_result, gsb_result, phishtank_result, urlscan_result, checkphish_result, page_title, page_html, ssl_result = external_results

                # Validate concurrent task results
                vt_result = vt_result if isinstance(vt_result, dict) else {}
                gsb_result = gsb_result if isinstance(gsb_result, dict) else {}
                phishtank_result = phishtank_result if isinstance(phishtank_result, dict) else {}
                urlscan_result = urlscan_result if isinstance(urlscan_result, dict) else {}
                checkphish_result = checkphish_result if isinstance(checkphish_result, dict) else {}
                ssl_result = ssl_result if isinstance(ssl_result, dict) else {"valid": None}

                # Handle potential None or invalid results
                screenshot_url = urlscan_result.get("screenshot_url") if isinstance(urlscan_result, dict) else None

                # Handle exceptions (same logic as single scan)
                if isinstance(vt_result, Exception):
                    vt_result = {
                        "malicious": 0,
                        "suspicious": 0,
                        "harmless": 0,
                        "undetected": 0,
                        "total_engines": 0,
                        "scan_url": "",
                        "threat_names": [],
                        "status": "unavailable",
                        "error": str(vt_result),
                    }
                if isinstance(gsb_result, Exception):
                    gsb_result = {
                        "is_safe": True,
                        "threat_types": [],
                        "platform_types": [],
                        "status": "unavailable",
                        "error": str(gsb_result),
                    }
                if isinstance(phishtank_result, Exception):
                    phishtank_result = {
                        "status": "unavailable",
                        "in_database": False,
                        "is_phish": False,
                        "verified": False,
                        "error": str(phishtank_result),
                    }
                if isinstance(urlscan_result, Exception):
                    urlscan_result = {
                        "status": "unavailable",
                        "found": False,
                        "malicious": False,
                        "score": 0,
                        "error": str(urlscan_result),
                        "report_url": "",
                    }
                if isinstance(checkphish_result, Exception):
                    checkphish_result = {
                        "status": "unavailable",
                        "malicious": False,
                        "score": 0,
                        "error": str(checkphish_result),
                    }
                
                # =====================================================
                # LAYER 5: ADVANCED PAGE ANALYSIS
                # =====================================================
                layer5_result = {
                    "page_title": page_title if not isinstance(page_title, Exception) else "",
                    "login_form_suspicion": 0,
                    "brand_impersonation_suspicion": 0,
                    "title_domain_mismatch_suspicion": 0,
                    "total_layer5_suspicion": 0,
                }
                
                if not isinstance(page_html, Exception) and page_html:
                    # Run Layer 5 analyses sequentially
                    layer5_result["login_form_suspicion"] = await login_form_detection(page_html, normalized_url)
                    layer5_result["brand_impersonation_suspicion"] = await brand_impersonation_check(page_html, normalized_url)
                    
                    if not isinstance(page_title, Exception) and page_title:
                        layer5_result["title_domain_mismatch_suspicion"] = await page_title_domain_mismatch_check(page_title, normalized_url)
                
                layer5_result["total_layer5_suspicion"] = (
                    layer5_result["login_form_suspicion"] +
                    layer5_result["brand_impersonation_suspicion"] +
                    layer5_result["title_domain_mismatch_suspicion"]
                )
                
                # Handle SSL result if exception
                if isinstance(ssl_result, Exception):
                    ssl_result = {"valid": None, "self_signed": False, "domain_match": False, "error": str(ssl_result)}
                
                # Fuse results with Layer 5 and SSL scoring
                fused = combine(
                    ai_result, vt_result, gsb_result, phishtank_result, urlscan_result, checkphish_result,
                    url=normalized_url,
                    layer5_suspicion=layer5_result["total_layer5_suspicion"],
                    ssl_result=ssl_result
                )
                
                # Create response
                response = ScanResponse(
                    url=normalized_url,
                    verdict=fused["verdict"],
                    confidence=fused["confidence"],
                    threat_score=fused["threat_score"],
                    ai_result=ai_result,
                    vt_result=vt_result,
                    gsb_result=gsb_result,
                    phishtank_result=phishtank_result,
                    urlscan_result=urlscan_result,
                    checkphish_result=checkphish_result,
                    fusion_explanation=fused["explanation"],
                    layer5_result=layer5_result,
                    explanation=explanation,
                    timestamp=datetime.utcnow().isoformat()
                )
                
                # Cache the result
                _set_cached_result(normalized_url, response.dict())
                
                # Save to history
                save_scan({**response.dict(), "scan_type": "batch"})
                
                return response
                
            except Exception as e:
                # Return error result for this URL
                return ScanResponse(
                    url=url,
                    verdict="ERROR",
                    confidence=0.0,
                    threat_score=0,
                    ai_result={"prediction": "Error", "confidence": 0.0, "probabilities": {}, "mode": "error"},
                    vt_result={"status": "error", "error": str(e)},
                    gsb_result={"status": "error", "error": str(e)},
                    phishtank_result={"status": "error", "error": str(e)},
                    urlscan_result={"status": "error", "error": str(e)},
                    checkphish_result={"status": "error", "error": str(e)},
                    fusion_explanation=f"Error processing URL: {str(e)}",
                    timestamp=datetime.utcnow().isoformat()
                )
        
        # Run all scans in parallel
        results = await asyncio.gather(*[scan_single_url(url) for url in urls_to_scan])
        
        return BatchScanResponse(
            results=results,
            total_urls=len(request.urls),
            processed_urls=len(results),
            timestamp=datetime.utcnow().isoformat()
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
