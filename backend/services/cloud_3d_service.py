"""
Free Cloud 3D Reconstruction Service
------------------------------------
Provides a 100% free, zero-credit Cloud AI pipeline using public Hugging Face
Gradio Spaces (no paid API keys required; optional free HF_TOKEN increases ZeroGPU quota):

1. tencent/Hunyuan3D-2:
   - High-fidelity single/multi-view textured 3D GLB mesh generation.
2. frogleo/Image-to-3D:
   - Fast neural 3D shape synthesis from an input photograph.
3. VAST-AI/TripoSG:
   - High-resolution 3D shape generation via Rectified Flow models.
4. Fallback to Local Offline Engine:
   - If Spaces are busy/offline, automatically falls back to the 100% offline local engine.
"""

import os
import shutil
from pathlib import Path
from typing import List, Dict, Any, Optional, Callable
from backend.config import settings, load_dynamic_settings


def _extract_glb_from_result(res: Any) -> Optional[str]:
    """Extracts a local file path ending in .glb (or .obj) from a Gradio response."""
    if isinstance(res, str) and os.path.exists(res):
        if res.lower().endswith((".glb", ".obj")):
            return res
        return None

    if isinstance(res, dict):
        p = res.get("path") or res.get("url")
        if isinstance(p, str) and os.path.exists(p) and p.lower().endswith((".glb", ".obj")):
            return p
        return None

    if isinstance(res, (tuple, list)):
        # Prefer .glb first, then .obj
        for ext in (".glb", ".obj"):
            for item in res:
                if isinstance(item, str) and os.path.exists(item) and item.lower().endswith(ext):
                    return item
                if isinstance(item, dict):
                    p = item.get("path")
                    if isinstance(p, str) and os.path.exists(p) and p.lower().endswith(ext):
                        return p
    return None


class HFTripoSRService:
    """
    100% Free Cloud 3D Engine using open-source Hugging Face Spaces
    (Hunyuan3D-2, Image-to-3D, and TripoSG). Zero paid credits required.
    """

    @classmethod
    def get_token(cls) -> Optional[str]:
        dyn = load_dynamic_settings()
        if dyn.get("hf_token"):
            return dyn["hf_token"].strip()
        if getattr(settings, "HF_TOKEN", None):
            return settings.HF_TOKEN.strip()
        env_val = os.getenv("HF_TOKEN")
        if env_val:
            return env_val.strip()
        return None

    @classmethod
    def generate_3d(
        cls,
        image_paths: List[Path],
        output_glb_path: Path,
        log_callback: Optional[Callable[[str, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Attempts to generate a 3D mesh via 100% Free Hugging Face Spaces.
        Returns metadata dict on success, or None to fall back to the local offline engine.
        """
        if not image_paths:
            return None

        primary_image = image_paths[0]
        if not primary_image.exists():
            return None

        hf_token = cls.get_token()

        try:
            from gradio_client import Client, handle_file
        except ImportError:
            if log_callback:
                log_callback("gradio_client not installed; skipping Hugging Face Spaces.", "WARNING")
            return None

        candidate_spaces = [
            ("tencent/Hunyuan3D-2", "hunyuan3d"),
            ("frogleo/Image-to-3D", "imageto3d"),
            ("VAST-AI/TripoSG", "triposg"),
        ]

        for space_name, space_type in candidate_spaces:
            if cancel_check and cancel_check():
                return None

            try:
                if log_callback:
                    log_callback(f"[Hugging Face] Connecting to free space: {space_name}...", "INFO")

                client = Client(space_name, token=hf_token or None)
                glb_candidate = None

                if space_type == "hunyuan3d":
                    if log_callback:
                        log_callback("[Hugging Face Hunyuan3D-2] Generating textured 3D mesh...", "INFO")
                    mv_kwargs: Dict[str, Any] = {}
                    if len(image_paths) >= 2:
                        mv_kwargs["mv_image_front"] = handle_file(str(image_paths[0]))
                        mv_kwargs["mv_image_back"] = handle_file(str(image_paths[1]))
                    if len(image_paths) >= 3:
                        mv_kwargs["mv_image_left"] = handle_file(str(image_paths[2]))
                    if len(image_paths) >= 4:
                        mv_kwargs["mv_image_right"] = handle_file(str(image_paths[3]))

                    res = client.predict(
                        image=handle_file(str(primary_image)),
                        steps=20,
                        guidance_scale=5.0,
                        octree_resolution=256,
                        check_box_rembg=True,
                        num_chunks=8000,
                        randomize_seed=True,
                        api_name="/generation_all",
                        **mv_kwargs
                    )
                    glb_candidate = _extract_glb_from_result(res)

                elif space_type == "imageto3d":
                    if log_callback:
                        log_callback(f"[Hugging Face {space_name}] Synthesizing 3D geometry from photograph...", "INFO")
                    res = client.predict(
                        image=handle_file(str(primary_image)),
                        steps=5,
                        guidance_scale=5.5,
                        seed=1234,
                        octree_resolution=256,
                        num_chunks=8000,
                        target_face_num=10000,
                        randomize_seed=True,
                        api_name="/gen_shape"
                    )
                    glb_candidate = _extract_glb_from_result(res)

                elif space_type == "triposg":
                    if log_callback:
                        log_callback("[Hugging Face TripoSG] Generating high-res 3D mesh...", "INFO")
                    res = client.predict(
                        image=handle_file(str(primary_image)),
                        num_inference_steps=30,
                        guidance_scale=7.0,
                        simplify=True,
                        target_face_num=50000,
                        api_name="/image_to_3d"
                    )
                    glb_candidate = _extract_glb_from_result(res)

                if glb_candidate and os.path.exists(glb_candidate):
                    output_glb_path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(glb_candidate, output_glb_path)
                    if log_callback:
                        log_callback(f"[Hugging Face] 3D model generated successfully via {space_name}!", "INFO")
                    return {
                        "source": "huggingface_space",
                        "space": space_name,
                        "glb_path": str(output_glb_path)
                    }

            except Exception as e:
                err_str = str(e)
                if log_callback:
                    log_callback(f"[Hugging Face {space_name}] Unavailable ({err_str[:90]})...", "WARNING")
                continue

        return None
