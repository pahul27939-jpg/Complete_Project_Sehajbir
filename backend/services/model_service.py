import math
import re
import sys
from pathlib import Path
from typing import Dict, Optional
from urllib.parse import urlparse

# Ensure project root is on sys.path so that `models` and `backend` packages are importable
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

TORCH_IMPORT_ERROR: Optional[Exception] = None
_shap_available = False

try:
    import numpy as np
    import torch
    from transformers import AutoTokenizer

    from models.models import MultiChannelFusionNetwork
except Exception as exc:
    np = None
    torch = None
    AutoTokenizer = None
    MultiChannelFusionNetwork = None
    TORCH_IMPORT_ERROR = exc

try:
    import shap
    _shap_available = True
except ImportError:
    shap = None

_model = None
_tokenizer = None


def _fallback_result(reason: str) -> Dict[str, str]:
    return {"mode": "heuristic", "reason": reason}


def _is_ipv4_host(hostname: str) -> bool:
    return bool(re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", hostname or ""))


def _heuristic_predict(url: str, js_trace: str = "") -> Dict:
    parsed = urlparse(url)
    hostname = (parsed.hostname or "").lower()
    path = (parsed.path or "").lower()
    lowered_url = url.lower()
    lowered_js = (js_trace or "").lower()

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
    if _is_ipv4_host(hostname):
        score += 0.25
    if "@" in url:
        score += 0.25
    if "xn--" in hostname:
        score += 0.15
    if len(url) > 90:
        score += 0.1
    if hostname.count(".") >= 3:
        score += 0.1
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
    }


def load_model(model_path: str = None):
    global _model, _tokenizer
    if _model is not None:
        return _model

    if model_path is None:
        resolved_model_path = ROOT / "models" / "multi_channel_phishing.pth"
    else:
        resolved_model_path = Path(model_path)
        if not resolved_model_path.is_absolute():
            resolved_model_path = ROOT / resolved_model_path

    if TORCH_IMPORT_ERROR is not None:
        _model = _fallback_result(f"PyTorch stack unavailable: {TORCH_IMPORT_ERROR}")
        return _model

    if not resolved_model_path.exists():
        _model = _fallback_result(f"Model weights not found at {resolved_model_path}")
        return _model

    _model = MultiChannelFusionNetwork(num_classes=3)
    state_dict = torch.load(resolved_model_path, map_location=torch.device("cpu"))
    _model.load_state_dict(state_dict, strict=False)
    _model.eval()
    _tokenizer = AutoTokenizer.from_pretrained("distilbert-base-uncased")
    return _model


def tokenize_url(url: str):
    global _tokenizer
    if _tokenizer is None:
        _tokenizer = AutoTokenizer.from_pretrained("distilbert-base-uncased")
    return _tokenizer(
        url,
        padding="max_length",
        truncation=True,
        max_length=200,
        return_tensors="pt",
    )


def encode_chars(text: str, max_len: int):
    encoded = np.zeros(max_len, dtype=np.int64)
    for i, char in enumerate(text[:max_len]):
        val = ord(char)
        encoded[i] = val if val < 128 else 0
    return torch.tensor(encoded, dtype=torch.long).unsqueeze(0)


def get_shap_explanation(url: str, js_trace: str = "") -> Optional[Dict[str, float]]:
    """
    Explain the predicted class using SHAP over channel gates at the fusion stage.
    Each SHAP feature controls one channel contribution before fusion.
    """
    if not _shap_available or TORCH_IMPORT_ERROR is not None:
        return None

    model = load_model("models/multi_channel_phishing.pth")
    if isinstance(model, dict) and model.get("mode") == "heuristic":
        return None

    with torch.no_grad():
        encoded_url_llm = tokenize_url(url)
        encoded_url_char = encode_chars(url, 200)
        encoded_js = encode_chars(js_trace or "", 500)

        llm_feat = model.llm_channel(
            encoded_url_llm["input_ids"],
            encoded_url_llm["attention_mask"],
        )
        cnn_feat = model.cnn_channel(encoded_url_char)
        js_feat = model.js_channel(encoded_js)

        fused_features = torch.cat((llm_feat, cnn_feat, js_feat), dim=1)
        fused = model.fusion(fused_features)
        logits = model.classifier(fused)
        probs = torch.nn.functional.softmax(logits, dim=1).squeeze(0).cpu().numpy()
        pred_idx = int(np.argmax(probs))

    llm_feat_cpu = llm_feat.detach().cpu()
    cnn_feat_cpu = cnn_feat.detach().cpu()
    js_feat_cpu = js_feat.detach().cpu()

    def _channel_gate_predict(channel_gates):
        gates = np.asarray(channel_gates, dtype=np.float32)
        if gates.ndim == 1:
            gates = gates.reshape(1, -1)

        gate_tensor = torch.tensor(gates, dtype=llm_feat_cpu.dtype)
        with torch.no_grad():
            llm_scaled = llm_feat_cpu.repeat(gate_tensor.size(0), 1) * gate_tensor[:, 0:1]
            cnn_scaled = cnn_feat_cpu.repeat(gate_tensor.size(0), 1) * gate_tensor[:, 1:2]
            js_scaled = js_feat_cpu.repeat(gate_tensor.size(0), 1) * gate_tensor[:, 2:3]

            gated_fusion_input = torch.cat((llm_scaled, cnn_scaled, js_scaled), dim=1)
            gated_fused = model.fusion(gated_fusion_input)
            gated_logits = model.classifier(gated_fused)
            gated_probs = torch.nn.functional.softmax(gated_logits, dim=1)[:, pred_idx]
        return gated_probs.cpu().numpy()

    try:
        background = np.zeros((1, 3), dtype=np.float32)
        explainer = shap.KernelExplainer(_channel_gate_predict, background)
        shap_values = explainer.shap_values(np.ones((1, 3), dtype=np.float32), nsamples=8)

        shap_array = np.asarray(shap_values, dtype=np.float32)
        if shap_array.ndim == 1:
            channel_values = shap_array
        else:
            channel_values = shap_array[0]

        explanation = {
            "LLM_Channel": float(channel_values[0]),
            "CNN_Channel": float(channel_values[1]),
            "LSTM_Channel": float(channel_values[2]),
        }
        top_items = sorted(explanation.items(), key=lambda item: abs(item[1]), reverse=True)[:3]
        return dict(top_items)
    except Exception:
        return None


def predict(url: str, js_trace: str = ""):
    model = load_model("models/multi_channel_phishing.pth")
    if isinstance(model, dict) and model.get("mode") == "heuristic":
        return _heuristic_predict(url, js_trace)

    with torch.no_grad():
        encoded_url_llm = tokenize_url(url)
        encoded_url_char = encode_chars(url, 200)
        encoded_js = encode_chars(js_trace or "", 500)

        outputs, attention_weights = model(
            encoded_url_llm["input_ids"],
            encoded_url_llm["attention_mask"],
            encoded_url_char,
            encoded_js,
            return_attention_weights=True,
        )
        probs = torch.nn.functional.softmax(outputs, dim=1).squeeze(0).cpu().numpy()
        serialized_attention_weights = [
            layer_attention.squeeze(0).cpu().tolist()
            for layer_attention in attention_weights
        ]

    classes = {0: "Benign", 1: "Phishing", 2: "Malware"}
    pred_idx = int(np.argmax(probs))
    prediction = classes[pred_idx]

    return {
        "prediction": prediction,
        "probabilities": {classes[i]: float(probs[i]) for i in range(3)},
        "confidence": float(probs[pred_idx]),
        "mode": "model",
        "attention_weights": serialized_attention_weights,
    }
