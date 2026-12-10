import pytest
import numpy as np
import cv2
from pathlib import Path
from backend.services.gemini_service import GeminiVisionService

def test_gemini_service_empty_input():
    res = GeminiVisionService.analyze_coverage_and_angles([])
    assert res["coverage_score"] == 0
    assert res["ready_for_3d"] is False
    assert len(res["missing_angles"]) >= 1

def test_gemini_service_heuristic_fallback(tmp_path):
    img_1 = tmp_path / "front.jpg"
    img_2 = tmp_path / "side.jpg"

    dummy_img = np.full((300, 300, 3), 120, dtype=np.uint8)
    cv2.imwrite(str(img_1), dummy_img)
    cv2.imwrite(str(img_2), dummy_img)

    # 1 image analysis
    res_1 = GeminiVisionService.analyze_coverage_and_angles([img_1])
    assert res_1["coverage_score"] == 35
    assert res_1["ready_for_3d"] is True
    assert any("90°" in m["view"] for m in res_1["missing_angles"])

    # 2 image analysis
    res_2 = GeminiVisionService.analyze_coverage_and_angles([img_1, img_2])
    assert res_2["coverage_score"] == 65
    assert res_2["ready_for_3d"] is True

def test_gemini_smart_crop():
    dummy_img = np.zeros((1000, 1000, 3), dtype=np.uint8)
    # Put a white rectangle in the center
    cv2.rectangle(dummy_img, (300, 200), (700, 800), (255, 255, 255), -1)

    box_2d = [200, 300, 800, 700] # [ymin, xmin, ymax, xmax]
    cropped = GeminiVisionService.smart_crop_object(dummy_img, box_2d)

    # Cropped height and width should be around 600-700px (with 5% padding)
    h, w = cropped.shape[:2]
    assert 500 < h <= 1000
    assert 350 < w <= 1000


def test_gemini_active_model_fallback_and_list_unwrap(tmp_path, monkeypatch):
    """Verifies active Flash Lite model default, 404/503 fallback, and list-JSON handling."""
    import json
    import httpx

    img_1 = tmp_path / "view1.jpg"
    cv2.imwrite(str(img_1), np.full((120, 120, 3), 180, dtype=np.uint8))

    monkeypatch.setattr(GeminiVisionService, "get_api_key", classmethod(lambda cls: "test-key"))

    called_urls = []

    class DummyResp:
        def __init__(self, status_code, body):
            self.status_code = status_code
            self._body = body

        def json(self):
            return self._body

    class DummyClient:
        def __init__(self, *a, **k):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def post(self, url, json=None):
            called_urls.append(url)
            if "gemini-3.5-flash-lite:" in url:
                return DummyResp(503, {"error": {"code": 503}})
            return DummyResp(200, {
                "candidates": [{
                    "content": {
                        "parts": [{
                            "text": '[{"object_name": "Nandi Bull", "coverage_score": 40, "ready_for_3d": true, "images_analyzed": [{"image_index": 0, "view": "Front", "azimuth_deg": 0, "elevation": "eye-level", "box_2d": [100, 100, 900, 900], "quality_score": 0.95}], "missing_angles": []}]'
                        }]
                    }
                }]
            })

    monkeypatch.setattr(httpx, "Client", DummyClient)

    res = GeminiVisionService.analyze_coverage_and_angles([img_1])
    assert any("gemini-3.5-flash-lite:generateContent" in u for u in called_urls)
    assert any("gemini-flash-lite-latest:generateContent" in u for u in called_urls)
    assert res["object_name"] == "Nandi Bull"
    assert res["provider"] == "gemini-flash-lite-latest"
    assert res["images_analyzed"][0]["filename"] == "view1.jpg"
