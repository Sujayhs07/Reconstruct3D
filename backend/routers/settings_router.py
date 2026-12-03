from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from backend.config import settings, load_dynamic_settings, save_dynamic_settings

router = APIRouter(prefix="/api/settings", tags=["settings"])

class SettingsUpdateRequest(BaseModel):
    hf_token: Optional[str] = None
    gemini_api_key: Optional[str] = None
    engine_preference: Optional[str] = None
    cpu_threads: Optional[str] = None
    max_ram_mb: Optional[str] = None
    sift_features: Optional[int] = None
    poisson_depth: Optional[int] = None

@router.get("")
def get_settings():
    dyn = load_dynamic_settings()
    hf_tok = dyn.get("hf_token") or settings.HF_TOKEN or ""
    gemini_key = dyn.get("gemini_api_key") or settings.GEMINI_API_KEY or ""
    masked_gemini = f"{gemini_key[:4]}...{gemini_key[-4:]}" if len(gemini_key) >= 8 else ("****" if gemini_key else "")
    return {
        "hf_token_configured": bool(hf_tok),
        "gemini_api_key_configured": bool(gemini_key),
        "gemini_api_key_masked": masked_gemini,
        "engine_preference": dyn.get("engine_preference", "auto"),
        "cpu_threads": dyn.get("cpu_threads", "-1"),
        "max_ram_mb": dyn.get("max_ram_mb", "8192"),
        "sift_features": dyn.get("sift_features", 2048),
        "poisson_depth": dyn.get("poisson_depth", 9),
        "free_cloud_engine": "Hugging Face Spaces (Hunyuan3D-2 / Image-to-3D / TripoSG - 100% Free)",
        "offline_engine": "Local CPU Engine (COLMAP + CPU Dense MVS + Open3D - 100% Free)"
    }

@router.post("")
def update_settings(req: SettingsUpdateRequest):
    updates = {}
    if req.hf_token is not None:
        tok_clean = req.hf_token.strip()
        updates["hf_token"] = tok_clean
        settings.HF_TOKEN = tok_clean

    if req.gemini_api_key is not None:
        gemini_clean = req.gemini_api_key.strip()
        updates["gemini_api_key"] = gemini_clean
        settings.GEMINI_API_KEY = gemini_clean

    if req.engine_preference is not None:
        updates["engine_preference"] = req.engine_preference

    if req.cpu_threads is not None:
        updates["cpu_threads"] = req.cpu_threads

    if req.max_ram_mb is not None:
        updates["max_ram_mb"] = req.max_ram_mb

    if req.sift_features is not None:
        updates["sift_features"] = req.sift_features

    if req.poisson_depth is not None:
        updates["poisson_depth"] = req.poisson_depth

    saved = save_dynamic_settings(updates)
    return {
        "message": "Settings updated successfully",
        "hf_token_configured": bool(saved.get("hf_token")),
        "gemini_api_key_configured": bool(saved.get("gemini_api_key")),
        "engine_preference": saved.get("engine_preference", "auto")
    }
