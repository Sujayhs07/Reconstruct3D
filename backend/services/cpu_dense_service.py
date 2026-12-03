"""
CPU Dense Multi-View Stereo Service
-----------------------------------
Provides a pure-CPU dense stereo matching and point cloud fusion fallback when
COLMAP's PatchMatchStereo is unavailable (e.g., systems without an NVIDIA CUDA GPU).
Uses calibrated pinhole camera poses from COLMAP image_undistorter, OpenCV stereo
rectification + Semi-Global Block Matching (StereoSGBM), photometric gradient
filtering, and Open3D voxel fusion.
"""

import gc
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional, Callable
import cv2
import numpy as np
import open3d as o3d


def _qvec_to_rotmat(qvec: np.ndarray) -> np.ndarray:
    """Converts a normalized COLMAP quaternion (qw, qx, qy, qz) to a 3x3 rotation matrix."""
    norm = float(np.linalg.norm(qvec))
    q = qvec / norm if norm > 1e-12 else np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float64)
    qw, qx, qy, qz = q
    return np.array([
        [1 - 2 * qy**2 - 2 * qz**2, 2 * qx * qy - 2 * qz * qw, 2 * qx * qz + 2 * qy * qw],
        [2 * qx * qy + 2 * qz * qw, 1 - 2 * qx**2 - 2 * qz**2, 2 * qy * qz - 2 * qx * qw],
        [2 * qx * qz - 2 * qy * qw, 2 * qy * qz + 2 * qx * qw, 1 - 2 * qx**2 - 2 * qy**2]
    ], dtype=np.float64)


def _load_undistorted_colmap_txt(
    txt_dir: Path
) -> Tuple[Dict[int, Tuple[int, int, np.ndarray]], Dict[str, Dict[str, Any]], np.ndarray, np.ndarray]:
    """Parses undistorted COLMAP cameras.txt, images.txt, and points3D.txt."""
    cameras: Dict[int, Tuple[int, int, np.ndarray]] = {}
    with open(txt_dir / "cameras.txt", "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            cam_id = int(parts[0])
            model = parts[1]
            w, h = int(parts[2]), int(parts[3])
            params = list(map(float, parts[4:]))
            if model == "PINHOLE" and len(params) >= 4:
                fx, fy, cx, cy = params[:4]
            elif model == "SIMPLE_PINHOLE" and len(params) >= 3:
                fx = fy = params[0]
                cx, cy = params[1], params[2]
            else:
                fx = fy = params[0] if params else float(max(w, h))
                cx, cy = w / 2.0, h / 2.0
            K = np.array([[fx, 0.0, cx], [0.0, fy, cy], [0.0, 0.0, 1.0]], dtype=np.float64)
            cameras[cam_id] = (w, h, K)

    images: Dict[str, Dict[str, Any]] = {}
    with open(txt_dir / "images.txt", "r", encoding="utf-8") as f:
        non_comment_idx = 0
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            is_header = (non_comment_idx % 2 == 0)
            non_comment_idx += 1
            if not is_header:
                continue
            parts = line.split()
            if len(parts) < 10:
                continue
            img_id = int(parts[0])
            q = np.array(list(map(float, parts[1:5])), dtype=np.float64)
            t = np.array(list(map(float, parts[5:8])), dtype=np.float64)
            cam_id = int(parts[8])
            name = " ".join(parts[9:])
            R = _qvec_to_rotmat(q)
            center = -R.T @ t
            forward = R[2, :]
            images[name] = {
                "id": img_id,
                "R": R,
                "t": t,
                "C": center,
                "fwd": forward,
                "cam_id": cam_id,
                "name": name
            }

    pts_3d = []
    cols_3d = []
    with open(txt_dir / "points3D.txt", "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) >= 7:
                pts_3d.append([float(parts[1]), float(parts[2]), float(parts[3])])
                cols_3d.append([float(parts[4]) / 255.0, float(parts[5]) / 255.0, float(parts[6]) / 255.0])

    pts_arr = np.array(pts_3d, dtype=np.float64) if pts_3d else np.zeros((0, 3), dtype=np.float64)
    cols_arr = np.array(cols_3d, dtype=np.float64) if cols_3d else np.zeros((0, 3), dtype=np.float64)
    return cameras, images, pts_arr, cols_arr


def _select_stereo_pairs(
    images: Dict[str, Dict[str, Any]],
    neighbors_per_cam: int = 2,
    max_pairs: int = 45
) -> List[Tuple[str, str]]:
    """Selects nearby co-oriented camera pairs suitable for rectified stereo matching."""
    names = sorted(images.keys())
    pairs: List[Tuple[str, str]] = []
    seen = set()

    for n1 in names:
        c1 = images[n1]["C"]
        f1 = images[n1]["fwd"]
        candidates = []
        for n2 in names:
            if n1 == n2:
                continue
            if float(np.dot(f1, images[n2]["fwd"])) < 0.72:
                continue
            dist = float(np.linalg.norm(c1 - images[n2]["C"]))
            if dist > 1e-4:
                candidates.append((dist, n2))
        candidates.sort(key=lambda item: item[0])
        for _, n2 in candidates[:neighbors_per_cam]:
            key = tuple(sorted((n1, n2)))
            if key not in seen:
                seen.add(key)
                pairs.append((n1, n2))
                if len(pairs) >= max_pairs:
                    return pairs

    return pairs


def _rectify_stereo_pair(
    im1: np.ndarray,
    im2: np.ndarray,
    cam1: Dict[str, Any],
    cam2: Dict[str, Any],
    K1: np.ndarray,
    K2: np.ndarray,
    size: Tuple[int, int],
    zero_dist: np.ndarray
) -> Tuple[
    np.ndarray,
    np.ndarray,
    Dict[str, Any],
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
]:
    """Rectifies a camera pair and swaps orientation if needed so disparity is positive."""
    R1 = cam1["R"]
    t1 = cam1["t"].reshape(3, 1)
    R2 = cam2["R"]
    t2 = cam2["t"].reshape(3, 1)
    R_rel = R2 @ R1.T
    t_rel = t2 - R_rel @ t1

    R_rect1, R_rect2, P1, P2, Q, _, _ = cv2.stereoRectify(
        K1, zero_dist, K2, zero_dist, size, R_rel, t_rel, flags=cv2.CALIB_ZERO_DISPARITY, alpha=0.8
    )

    if float(np.asarray(P2)[0, 3]) > 0.0:
        im1, im2 = im2, im1
        cam1, cam2 = cam2, cam1
        K1, K2 = K2, K1
        R1 = cam1["R"]
        t1 = cam1["t"].reshape(3, 1)
        R2 = cam2["R"]
        t2 = cam2["t"].reshape(3, 1)
        R_rel = R2 @ R1.T
        t_rel = t2 - R_rel @ t1
        R_rect1, R_rect2, P1, P2, Q, _, _ = cv2.stereoRectify(
            K1, zero_dist, K2, zero_dist, size, R_rel, t_rel, flags=cv2.CALIB_ZERO_DISPARITY, alpha=0.8
        )

    return (
        np.asarray(im1),
        np.asarray(im2),
        cam1,
        K1,
        K2,
        np.asarray(R_rect1, dtype=np.float64),
        np.asarray(R_rect2, dtype=np.float64),
        np.asarray(P1, dtype=np.float64),
        np.asarray(P2, dtype=np.float64),
        np.asarray(Q, dtype=np.float64),
    )


class CPUDenseService:
    """Computes dense multi-view stereo point clouds on CPU using OpenCV StereoSGBM."""

    @staticmethod
    def run_cpu_stereo_fusion(
        dense_workspace_dir: Path,
        output_ply_path: Path,
        colmap_service: Any,
        max_stereo_dim: int = 800,
        log_callback: Optional[Callable[[str, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Exports calibrated pinhole cameras from COLMAP's dense workspace, rectifies
        neighboring image pairs, computes SGBM disparity maps, and fuses valid 3D
        points with the sparse SfM model into a unified dense PLY cloud.
        """
        sparse_bin_dir = dense_workspace_dir / "sparse"
        images_dir = dense_workspace_dir / "images"
        if not sparse_bin_dir.exists() or not images_dir.exists():
            return None

        txt_dir = dense_workspace_dir / "sparse_txt"
        exported_ok = colmap_service.export_model_to_txt(sparse_bin_dir, txt_dir)
        if not exported_ok or not (txt_dir / "images.txt").exists() or not (txt_dir / "points3D.txt").exists():
            return None

        cameras, images, sparse_pts, sparse_cols = _load_undistorted_colmap_txt(txt_dir)
        if len(images) < 2 or len(sparse_pts) < 10:
            return None

        pairs = _select_stereo_pairs(images)
        if not pairs:
            return None

        if log_callback:
            log_callback(f"Running CPU Dense Stereo fusion across {len(pairs)} calibrated camera pairs...", "INFO")

        q_low = np.quantile(sparse_pts, 0.03, axis=0)
        q_high = np.quantile(sparse_pts, 0.97, axis=0)
        extent = float(np.linalg.norm(q_high - q_low))
        if extent <= 1e-6:
            return None
        pad = extent * 0.22
        bbox_min = q_low - pad
        bbox_max = q_high + pad

        all_pts = [sparse_pts]
        all_cols = [sparse_cols]
        pairs_fused = 0
        zero_dist = np.zeros(4, dtype=np.float64)

        for idx, (ref_name, src_name) in enumerate(pairs):
            if cancel_check and cancel_check():
                raise InterruptedError("Reconstruction canceled by user.")

            im1 = cv2.imread(str(images_dir / ref_name))
            im2 = cv2.imread(str(images_dir / src_name))
            if im1 is None or im2 is None:
                continue

            h1_0, w1_0 = im1.shape[:2]
            h2_0, w2_0 = im2.shape[:2]
            scale_factor = min(1.0, float(max_stereo_dim) / float(max(h1_0, w1_0)))
            w = max(64, int(w1_0 * scale_factor))
            h = max(64, int(h1_0 * scale_factor))

            im1_s = np.asarray(cv2.resize(im1, (w, h), interpolation=cv2.INTER_AREA)) if (w1_0, h1_0) != (w, h) else np.asarray(im1)
            im2_s = np.asarray(cv2.resize(im2, (w, h), interpolation=cv2.INTER_AREA)) if (w2_0, h2_0) != (w, h) else np.asarray(im2)

            cam1 = images[ref_name]
            cam2 = images[src_name]
            K1 = cameras[cam1["cam_id"]][2].copy()
            K2 = cameras[cam2["cam_id"]][2].copy()

            # Independently scale intrinsics in case cameras have distinct source dimensions
            K1[0, :] *= float(w) / float(max(w1_0, 1))
            K1[1, :] *= float(h) / float(max(h1_0, 1))
            K2[0, :] *= float(w) / float(max(w2_0, 1))
            K2[1, :] *= float(h) / float(max(h2_0, 1))

            del im1, im2

            im1_s, im2_s, cam1, K1, K2, R_rect1, R_rect2, P1, P2, Q = _rectify_stereo_pair(
                im1_s, im2_s, cam1, cam2, K1, K2, (w, h), zero_dist
            )

            R1 = cam1["R"]
            t1 = cam1["t"].reshape(3, 1)

            map1x, map1y = cv2.initUndistortRectifyMap(K1, zero_dist, R_rect1, P1, (w, h), cv2.CV_32FC1)
            map2x, map2y = cv2.initUndistortRectifyMap(K2, zero_dist, R_rect2, P2, (w, h), cv2.CV_32FC1)
            rect1 = np.asarray(cv2.remap(im1_s, map1x, map1y, cv2.INTER_LINEAR))
            rect2 = np.asarray(cv2.remap(im2_s, map2x, map2y, cv2.INTER_LINEAR))
            del im1_s, im2_s, map1x, map1y, map2x, map2y

            pts_rect1 = R_rect1 @ (R1 @ sparse_pts.T + t1)
            z_r = pts_rect1[2]
            z_pos = z_r > 1e-4
            median_depth = float(np.median(z_r[z_pos])) if np.any(z_pos) else 5.0
            min_z = max(1e-3, median_depth * 0.05)
            max_z = max(min_z * 10.0, median_depth * 5.0)

            z_ok = z_r > min_z
            d_min, num_disp = 0, 128
            if np.any(z_ok):
                u_r = P1[0, 0] * pts_rect1[0, z_ok] / z_r[z_ok] + P1[0, 2]
                v_r = P1[1, 1] * pts_rect1[1, z_ok] / z_r[z_ok] + P1[1, 2]
                in_frame = (u_r >= 0) & (u_r < w) & (v_r >= 0) & (v_r < h)
                if np.sum(in_frame) >= 10 and abs(P2[0, 0]) > 1e-6:
                    baseline = abs(P2[0, 3] / P2[0, 0])
                    expected_disp = P1[0, 0] * baseline / z_r[z_ok][in_frame]
                    d_min = max(0, int(np.floor(np.quantile(expected_disp, 0.05))) - 24)
                    d_max = int(np.ceil(np.quantile(expected_disp, 0.95))) + 24
                    d_min = min(d_min, max(0, w - 64))
                    d_max = min(d_max, w - 16)
                    num_disp = max(32, ((d_max - d_min + 15) // 16) * 16)
                    num_disp = min(num_disp, 256, ((w - d_min - 8) // 16) * 16)

            if num_disp < 16 or d_min + num_disp >= w - 5:
                del rect1, rect2
                continue

            g1 = cv2.cvtColor(rect1, cv2.COLOR_BGR2GRAY)
            g2 = cv2.cvtColor(rect2, cv2.COLOR_BGR2GRAY)
            del rect2

            stereo = cv2.StereoSGBM.create(
                minDisparity=d_min,
                numDisparities=num_disp,
                blockSize=5,
                P1=8 * 3 * 5**2,
                P2=32 * 3 * 5**2,
                disp12MaxDiff=2,
                uniquenessRatio=10,
                speckleWindowSize=100,
                speckleRange=24
            )
            disp = np.asarray(stereo.compute(g1, g2), dtype=np.float32) / 16.0

            # Suppress textureless background wall noise via local gradient filter
            gx = np.asarray(cv2.Sobel(g1, cv2.CV_32F, 1, 0, ksize=3), dtype=np.float32)
            gy = np.asarray(cv2.Sobel(g1, cv2.CV_32F, 0, 1, ksize=3), dtype=np.float32)
            textured = (np.abs(gx) + np.abs(gy)) >= 12.0
            del g1, g2, gx, gy

            valid = (disp > d_min + 1.0) & (disp < d_min + num_disp - 1) & textured
            if not np.any(valid):
                del rect1, disp
                continue

            pts3d_rect = np.asarray(cv2.reprojectImageTo3D(disp, Q), dtype=np.float64)
            stride_mask = np.zeros_like(valid)
            stride_mask[::2, ::2] = True
            sel = valid & stride_mask

            p_rect = pts3d_rect[sel]
            cols_bgr = rect1[sel]
            del rect1, disp, pts3d_rect

            norms = np.linalg.norm(p_rect, axis=1)
            ok_d = np.isfinite(norms) & (norms > min_z) & (norms < max_z)
            p_rect = p_rect[ok_d]
            cols_bgr = cols_bgr[ok_d]
            if len(p_rect) == 0:
                continue

            X_cam1 = R_rect1.T @ p_rect.T
            X_world = (R1.T @ (X_cam1 - t1)).T

            in_box = np.all((X_world >= bbox_min) & (X_world <= bbox_max), axis=1)
            if np.any(in_box):
                all_pts.append(X_world[in_box])
                all_cols.append(cols_bgr[in_box][:, ::-1].astype(np.float64) / 255.0)
                pairs_fused += 1

            if idx % 10 == 9:
                gc.collect()

        if pairs_fused == 0:
            return None

        pts_cat = np.vstack(all_pts)
        cols_cat = np.vstack(all_cols)

        pcd = o3d.geometry.PointCloud()
        pcd.points = o3d.utility.Vector3dVector(pts_cat)
        pcd.colors = o3d.utility.Vector3dVector(cols_cat)

        voxel_size = max(1e-5, extent / 320.0)
        pcd = pcd.voxel_down_sample(voxel_size=voxel_size)

        output_ply_path.parent.mkdir(parents=True, exist_ok=True)
        o3d.io.write_point_cloud(output_ply_path, pcd, write_ascii=False)
        gc.collect()

        return {
            "point_count": len(pcd.points),
            "pairs_processed": pairs_fused,
            "fused_path": str(output_ply_path)
        }
