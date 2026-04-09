# 🚀 Quick Start Guide - Phishing Detection System

## Server Status
✅ **Server is RUNNING** at `http://localhost:8000`

### Key Information:
- **Python Version:** 3.13.5
- **Framework:** FastAPI + Uvicorn
- **AI Mode:** Heuristic (fallback - model file missing)
- **Port:** 8000
- **Frontend:** http://localhost:8000/static/index.html

---

## Access Points

### 🌐 Web Interface
```
http://localhost:8000/static/index.html
```

### 📡 API Endpoints
```
POST   http://localhost:8000/api/scan
GET    http://localhost:8000/api/history
POST   http://localhost:8000/api/email-scan
GET    http://localhost:8000/health
```

---

## Test the API

### Using Python
```python
import requests
import json

response = requests.post(
    "http://localhost:8000/api/scan",
    json={"url": "https://example.com", "js_trace": ""}
)
print(json.dumps(response.json(), indent=2))
```

### Using PowerShell
```powershell
$body = @{
    url = "https://example.com"
    js_trace = ""
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8000/api/scan" `
    -Method POST `
    -Body $body `
    -ContentType "application/json" | Select-Object -Expand Content | ConvertFrom-Json
```

---

## Configuration

### API Keys (Optional but recommended)
Edit `.env` file:
```
GOOGLE_API_KEY=your_google_safe_browsing_api_key
VT_API_KEY=your_virustotal_api_key
PORT=8000
```

Without keys: The system falls back to heuristic analysis.

---

## Features Available

✅ URL phishing detection with AI/heuristic methods
✅ Multi-channel threat intelligence
✅ Email header scanning capability
✅ Scan history tracking
✅ Result fusion from multiple sources
✅ Concurrent external API calls
✅ REST API with Swagger documentation

---

## Next Steps to Improve

### High Priority:
1. **Get the AI model:**
   - Run `python train.py` if training data available
   - Or obtain pre-trained `multi_channel_phishing.pth`

2. **Secure API Keys:**
   - Remove hardcoded keys from service files
   - Use environment variables properly

### Medium Priority:
3. Test all threat feed integrations
4. Verify scan history persistence
5. Test email scanning feature

### Nice to Have:
6. Set up proper logging
7. Add request rate limiting
8. Deploy using Docker
9. Add unit tests

---

## Project Files Overview

| File/Folder | Purpose |
|---|---|
| `backend/app.py` | FastAPI application entry point |
| `backend/routes/` | API endpoint definitions |
| `backend/services/` | External API integrations |
| `backend/utils/` | Helper functions (URL processing, result fusion) |
| `models/` | ML model storage and utilities |
| `frontend/` | Web UI (HTML/CSS/JS) |
| `phishguard-extension/` | Browser extension |
| `.env` | API key configuration |
| `TROUBLESHOOTING_REPORT.md` | Detailed issue analysis |

---

## Logs & Debugging

### Check Server Logs:
- Server logs are displayed in the terminal
- Model fallback status is logged at startup
- Each API request is logged with INFO level

### Common Log Messages:
```
INFO:     Started server process [PID]
AI model fallback active: Model weights not found...
INFO:     Application startup complete.
INFO:     127.0.0.1:XXXXX - "POST /api/scan HTTP/1.1" 200 OK
```

---

## Contact & Support

For issues or improvements needed:
1. Check `TROUBLESHOOTING_REPORT.md`
2. Review backend service error logs
3. Verify .env configuration
4. Test individual services in isolation

---

**Last Updated:** 2026-03-25
**Server Start Time:** Check terminal for timestamp
