import numpy as np
import cv2
from pathlib import Path
from backend.services.cloud_3d_service import HFTripoSRService
from backend.services.local_3d_engine import Local3DEngine
from backend.services.cpu_dense_service import _select_stereo_pairs, _qvec_to_rotmat, _rectify_stereo_pair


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


def test_cpu_dense_qvec_and_rectify():
    """Verifies quaternion normalization and stereo pair baseline rectification ordering."""
    R = _qvec_to_rotmat(np.array([2.0, 0.0, 0.0, 0.0]))
    assert np.allclose(R, np.eye(3))

    K = np.array([[500.0, 0.0, 160.0], [0.0, 500.0, 120.0], [0.0, 0.0, 1.0]], dtype=np.float64)
    cam_left = {"R": np.eye(3), "t": np.array([0.0, 0.0, 0.0])}
    cam_right = {"R": np.eye(3), "t": np.array([-0.5, 0.0, 0.0])}
    im = np.zeros((240, 320, 3), dtype=np.uint8)
    zero_dist = np.zeros(4, dtype=np.float64)

    # Even if passed right-before-left, P2[0, 3] must end up <= 0 (positive disparity convention)
    _, _, _, _, _, _, _, _, P2, _ = _rectify_stereo_pair(
        im, im, cam_right, cam_left, K.copy(), K.copy(), (320, 240), zero_dist
    )
    assert P2[0, 3] <= 0.0
