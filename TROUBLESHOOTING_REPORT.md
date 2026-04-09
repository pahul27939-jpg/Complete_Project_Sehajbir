# Troubleshooting Report: Phishing Detection System

## Summary
The application is a **FastAPI-based phishing detection system** with AI model integration and multi-channel analysis (VirusTotal, Google Safe Browsing, PhishTank, URLScan, CheckPhish). Current status: **Functional** with fallback heuristics active.

---

## Issues Found & Solutions

### 🔴 **CRITICAL: Security Issue - Hardcoded API Keys**

**Affected Files:**
- `backend/services/virustotal_service.py` (Line 5-7)
- `backend/services/google_sb_service.py` (Line 4-6)

**Problem:** API keys are hardcoded in the source code instead of using environment variables.

**Solution:**
```python
# Change from:
VT_API_KEY = os.environ.get('VT_API_KEY', 'hardcoded_key')

# To:
VT_API_KEY = os.environ.get('VT_API_KEY')
if not VT_API_KEY:
    raise ValueError("VT_API_KEY environment variable not set")
```

**How to fix:**
1. Add your actual API keys to `.env` file
2. Remove hardcoded defaults from service files
3. Set proper error handling for missing keys

---

### 🟡 **WARNING: Missing AI Model File**

**Issue:** `models/multi_channel_phishing.pth` not found
- **Current Status:** App uses heuristic fallback mode
- **Impact:** Reduces detection accuracy

**Symptoms:** Server logs show:
```
AI model fallback active: Model weights not found at ...multi_channel_phishing.pth
```

**Solutions:**

**Option A: Train the model (if dataset available)**
```bash
# Check if training data is available
python train.py
```

**Option B: Use fallback mode (current setup)**
- System will use heuristic rules for phishing detection
- Less accurate but functional for testing

**Option C: Download pre-trained model**
- Check project documentation for model download links
- Place in `models/` directory

---

### 🟡 **WARNING: Dependency Not in Requirements**

**Missing from requirements.txt:**
- `requests` - Currently used for HTTP operations
- `scikit-learn` - Listed in root requirements but not backend/requirements.txt

**Fix:**
Add to `backend/requirements.txt`:
```
requests>=2.30.0
scikit-learn>=1.3.0
```

---

### 🟢 **Working Components**

✅ FastAPI server runs successfully
✅ Routes defined correctly (scan, history, email_scan)
✅ CORS middleware configured
✅ Static files mounting configured
✅ Multiple external threat feeds integrated
✅ Result fusion logic implemented
✅ Async/concurrent processing enabled
✅ Scan history persistence

---

## How to Run the Application

### 1. **Install Dependencies**
```bash
pip install -r backend/requirements.txt
```

### 2. **Configure API Keys** (Optional)
Edit `.env`:
```
GOOGLE_API_KEY=your_actual_key
VT_API_KEY=your_actual_key
PORT=8000
```

### 3. **Start the Server**
```bash
# Option A: Using run_server.py (recommended)
python run_server.py

# Option B: Using uvicorn directly
python -m uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000
```

Server available at: `http://localhost:8000`

### 4. **Access Web Interface**
Open browser: `http://localhost:8000/static/index.html`

---

## API Endpoints

### POST /api/scan
Scan a URL for phishing threats

**Request:**
```json
{
  "url": "https://example.com",
  "js_trace": "optional javascript code"
}
```

**Response:**
```json
{
  "url": "https://example.com",
  "verdict": "SAFE|PHISHING|MALWARE",
  "confidence": 0.95,
  "threat_score": 25,
  "ai_result": {...},
  "vt_result": {...},
  "gsb_result": {...},
  "fusion_explanation": "..."
}
```

### GET /api/history
Get scan history

### POST /api/email-scan
Scan email headers

### GET /health
Health check endpoint

---

## Testing the Server

### Without running server (Quick test):
```python
from backend.services.model_service import predict
result = predict("https://example.com", "")
print(result)
```

### With running server:
```python
import httpx
import asyncio

async def test():
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/api/scan",
            json={"url": "https://example.com"}
        )
        print(response.json())

asyncio.run(test())
```

---

## Recommended Next Steps

### Priority 1 (Security):
- [ ] Remove hardcoded API keys
- [ ] Add `.env` to `.gitignore` if not already there
- [ ] Implement proper error handling for missing API keys

### Priority 2 (Functionality):
- [ ] Train or obtain the ML model
- [ ] Add missing dependencies to requirements.txt
- [ ] Test all external threat feed integrations

### Priority 3 (Quality):
- [ ] Add unit tests for each service
- [ ] Implement request validation
- [ ] Add logging for debugging
- [ ] Create API documentation (Swagger/OpenAPI)

### Priority 4 (Deployment):
- [ ] Dockerize the application (Dockerfile exists but needs testing)
- [ ] Set up production WSGI server (Gunicorn)
- [ ] Configure proper CORS for production
- [ ] Add rate limiting
- [ ] Implement caching for repeated URLs

---

## Environment Variables

Required (recommended):
```
GOOGLE_API_KEY=your_key
VT_API_KEY=your_key
PORT=8000
```

Optional:
```
DEBUG=false
LOG_LEVEL=INFO
SCAN_HISTORY_FILE=scan_history.json
```

---

## Project Structure Overview

```
├── backend/           → FastAPI application
│   ├── app.py        → Main application setup
│   ├── routes/       → API endpoints
│   └── services/     → External integrations
├── frontend/         → Web UI (HTML/CSS/JS)
├── models/           → ML models (missing .pth file)
├── data/             → Data loading utilities
└── phishguard-extension/ → Browser extension
```

---

## Common Issues & Solutions

| Issue | Cause | Solution |
|-------|-------|----------|
| `ModuleNotFoundError: No module named 'backend'` | Python path not set | Run from project root |
| `ConnectionRefusedError: [Errno 111] Connection refused` | Server not running | Start server first |
| `FileNotFoundError: multi_channel_phishing.pth` | Model missing | Use fallback mode or train model |
| `KeyError: 'GOOGLE_API_KEY'` | API key not configured | Set in .env file |
| `httpx.ReadTimeout` | External API slow | Increase timeout or check internet |

---

## Performance Notes

- Async/await enables concurrent external API calls
- Default timeout: 30 seconds per external request
- Scan history stored in JSON (not production-ready database)
- Scan results are cached in memory during session

---

Generated: 2026-03-25
