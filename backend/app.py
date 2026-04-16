from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, List
import json
import os
from datetime import datetime

from backend.routes.scan import router as scan_router
from backend.routes.email_scan import router as email_router
from backend.routes.history import router as history_router
from backend.services.model_service import load_model

limiter = Limiter(key_func=get_remote_address)

app = FastAPI(title="Phishing Detection API", version="1.0.0")
app.state.limiter = limiter
# app.add_middleware(SlowAPIMiddleware)  # Disabled - conflicts with body parameters

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development purposes
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request, exc):
    return JSONResponse(
        status_code=429,
        content={"message": "Rate limit exceeded. Try again later."},
    )

# Static files
frontend_path = os.path.join(os.path.dirname(__file__), "../frontend-new")
app.mount("/static", StaticFiles(directory=frontend_path), name="static")

# Include routers
app.include_router(scan_router, prefix="/api")
app.include_router(email_router, prefix="/api")
app.include_router(history_router, prefix="/api")

# Global model
model = None

@app.on_event("startup")
async def startup_event():
    global model
    model_path = "models/multi_channel_phishing.pth"
    model = load_model(model_path)
    if isinstance(model, dict) and model.get("mode") == "heuristic":
        print(f"AI model fallback active: {model.get('reason', 'unknown reason')}")
    else:
        print("Model loaded successfully")

@app.get("/health")
async def health_check():
    ai_mode = model.get("mode", "model") if isinstance(model, dict) else "model"
    return {"status": "ok", "model_loaded": model is not None, "ai_mode": ai_mode}

@app.get("/")
async def root():
    return {"message": "Backend running successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)