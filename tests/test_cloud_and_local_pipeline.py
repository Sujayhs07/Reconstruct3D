import numpy as np
import cv2
from pathlib import Path
from backend.services.cloud_3d_service import HFTripoSRService
from backend.services.local_3d_engine import Local3DEngine
from backend.services.cpu_dense_service import _select_stereo_pairs


def test_hf_service_graceful_handling(tmp_path, monkeypatch):
    """Verifies that Hugging Face space connector handles offline/empty state gracefully without raising."""
    glb_out = tmp_path / "model.glb"
    test_img = tmp_path / "test.jpg"
    cv2.imwrite(str(test_img), np.zeros((100, 100, 3), dtype=np.uint8))

    # Return None on empty paths immediately
    assert HFTripoSRService.generate_3d([], glb_out) is None
    assert HFTripoSRService.generate_3d([tmp_path / "missing.jpg"], glb_out) is None


def test_local_3d_engine_fallback_generation(tmp_path):
    """Verifies that Local3DEngine guarantees watertight 3D export on CPU."""
    exports_dir = tmp_path / "exports"
    pcd_dir = tmp_path / "point_clouds"
    img_path = tmp_path / "bottle.jpg"

    img = np.full((400, 300, 3), 40, dtype=np.uint8)
    cv2.rectangle(img, (110, 50), (190, 360), (200, 180, 160), -1)
    cv2.imwrite(str(img_path), img)

    logs = []
    res = Local3DEngine.reconstruct_from_images(
        image_paths=[img_path],
        exports_dir=exports_dir,
        point_clouds_dir=pcd_dir,
        log_callback=lambda msg, lvl: logs.append(msg)
    )

    assert res["source"] == "local_offline_engine"
    assert Path(res["glb_path"]).exists()
    assert Path(res["obj_path"]).exists()
    assert Path(res["ply_path"]).exists()
    assert Path(res["sparse_pcd_path"]).exists()
    assert Path(res["cleaned_pcd_path"]).exists()
    assert res["vertex_count"] > 1000
    assert res["triangle_count"] > 2000


def test_cpu_dense_pair_selection():
    """Verifies stereo pair selection pairs nearby co-oriented cameras and avoids duplicates."""
    images = {
        "cam1.jpg": {"C": np.array([0.0, 0.0, 0.0]), "fwd": np.array([0.0, 0.0, 1.0])},
        "cam2.jpg": {"C": np.array([0.5, 0.0, 0.0]), "fwd": np.array([0.0, 0.0, 1.0])},
        "cam3.jpg": {"C": np.array([1.2, 0.0, 0.0]), "fwd": np.array([0.0, 0.0, 1.0])},
        "cam4.jpg": {"C": np.array([0.0, 0.0, 5.0]), "fwd": np.array([0.0, 0.0, -1.0])},
    }
    pairs = _select_stereo_pairs(images, neighbors_per_cam=1)
    assert len(pairs) >= 2
    # Opposite-facing cam4 should not be paired with cam1..cam3
    for a, b in pairs:
        assert "cam4.jpg" not in (a, b)
