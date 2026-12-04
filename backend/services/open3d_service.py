import os
import open3d as o3d
import numpy as np
import trimesh
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional

class Open3DService:
    @staticmethod
    def compute_upright_rotation(camera_poses: List[Dict[str, Any]]) -> np.ndarray:
        """
        Computes a 3x3 proper rotation matrix (det = +1) that aligns COLMAP's
        OpenCV-convention world up direction (average camera -Y axis) to +Y up
        for Three.js / WebGL / glTF viewers.
        """
        if not camera_poses:
            return np.eye(3, dtype=np.float64)

        up_vectors = []
        for pose in camera_poses:
            rot = pose.get("rotation")
            if not rot or len(rot) != 4:
                continue
            q = np.asarray(rot, dtype=np.float64)
            norm = np.linalg.norm(q)
            if norm < 1e-12:
                continue
            qw, qx, qy, qz = q / norm
            # Second row of R converts world -> camera Y_down; negate for camera UP in world space
            row1 = np.array([
                2.0 * (qx * qy + qw * qz),
                1.0 - 2.0 * (qx * qx + qz * qz),
                2.0 * (qy * qz - qw * qx),
            ], dtype=np.float64)
            up_vectors.append(-row1)

        if not up_vectors:
            return np.eye(3, dtype=np.float64)

        mean_up = np.mean(up_vectors, axis=0)
        up_norm = np.linalg.norm(mean_up)
        if up_norm < 1e-8:
            # Opposite orientations cancel out; fall back to standard OpenCV Y-down -> Y-up flip
            return np.diag([1.0, -1.0, -1.0])
        mean_up = mean_up / up_norm

        target_up = np.array([0.0, 1.0, 0.0], dtype=np.float64)
        dot = float(np.clip(np.dot(mean_up, target_up), -1.0, 1.0))

        if dot > 0.999999:
            return np.eye(3, dtype=np.float64)
        if dot < -0.999999:
            return np.diag([1.0, -1.0, -1.0])

        v = np.cross(mean_up, target_up)
        s = float(np.linalg.norm(v))
        vx = np.array([
            [0.0, -v[2], v[1]],
            [v[2], 0.0, -v[0]],
            [-v[1], v[0], 0.0],
        ], dtype=np.float64)
        return np.eye(3, dtype=np.float64) + vx + (vx @ vx) * ((1.0 - dot) / (s * s))

    @staticmethod
    def orient_point_cloud_upright(
        pcd_path: Path | str,
        camera_poses: List[Dict[str, Any]],
        center: bool = True,
    ) -> bool:
        """
        Rotates a COLMAP point cloud from OpenCV camera orientation into +Y-up
        display coordinates and optionally centers it at the origin.
        """
        path = Path(pcd_path)
        if not path.exists():
            return False
        pcd = o3d.io.read_point_cloud(path)
        if pcd.is_empty():
            return False

        rot = Open3DService.compute_upright_rotation(camera_poses)
        pts = np.asarray(pcd.points, dtype=np.float64)
        pts = pts @ rot.T
        if center and len(pts) > 0:
            pts = pts - np.mean(pts, axis=0)
        pcd.points = o3d.utility.Vector3dVector(pts)

        if pcd.has_normals():
            norms = np.asarray(pcd.normals, dtype=np.float64)
            norms = norms @ rot.T
            pcd.normals = o3d.utility.Vector3dVector(norms)

        o3d.io.write_point_cloud(path, pcd, write_ascii=False)
        return True
    @staticmethod
    def load_point_cloud(pcd_path: Path | str) -> o3d.geometry.PointCloud:
        pcd = o3d.io.read_point_cloud(Path(pcd_path))
        if pcd.is_empty():
            raise ValueError(f"Point cloud at {pcd_path} is empty or unreadable.")
        return pcd

    @staticmethod
    def get_point_cloud_stats(pcd: o3d.geometry.PointCloud) -> Dict[str, Any]:
        points = np.asarray(pcd.points)
        count = len(points)
        if count == 0:
            return {"point_count": 0, "has_normals": False, "has_colors": False, "bounds_min": [], "bounds_max": [], "center": []}

        has_normals = pcd.has_normals()
        has_colors = pcd.has_colors()
        bbox = pcd.get_axis_aligned_bounding_box()
        bounds_min = bbox.get_min_bound().tolist()
        bounds_max = bbox.get_max_bound().tolist()
        center = pcd.get_center().tolist()

        return {
            "point_count": count,
            "has_normals": has_normals,
            "has_colors": has_colors,
            "bounds_min": [round(x, 4) for x in bounds_min],
            "bounds_max": [round(x, 4) for x in bounds_max],
            "center": [round(x, 4) for x in center]
        }

    @staticmethod
    def process_point_cloud(
        input_pcd_path: Path | str,
        output_cleaned_path: Path | str,
        nb_neighbors: int = 20,
        std_ratio: float = 2.0,
        estimate_normals_flag: bool = True
    ) -> Dict[str, Any]:
        """
        Applies Statistical Outlier Removal and Normal Estimation to the point cloud.
        """
        pcd = Open3DService.load_point_cloud(input_pcd_path)
        orig_count = len(pcd.points)

        # Statistical Outlier Removal (safe for small point clouds)
        if orig_count > 3:
            effective_neighbors = min(nb_neighbors, orig_count - 1)
            cleaned_pcd, _ = pcd.remove_statistical_outlier(
                nb_neighbors=effective_neighbors,
                std_ratio=std_ratio
            )
            if cleaned_pcd.is_empty():
                cleaned_pcd = pcd
        else:
            cleaned_pcd = pcd
        cleaned_count = len(cleaned_pcd.points)

        # Normal Estimation using adaptive radius for arbitrary SfM scene scale
        if (estimate_normals_flag or not cleaned_pcd.has_normals()) and cleaned_count >= 3:
            bbox = cleaned_pcd.get_axis_aligned_bounding_box()
            extent_diag = float(np.linalg.norm(bbox.get_extent()))
            adaptive_radius = max(0.1, extent_diag * 0.05) if extent_diag > 0 else 0.1
            cleaned_pcd.estimate_normals(
                search_param=o3d.geometry.KDTreeSearchParamHybrid(radius=adaptive_radius, max_nn=min(30, cleaned_count))
            )
            try:
                if cleaned_count >= 15:
                    cleaned_pcd.orient_normals_consistent_tangent_plane(k=min(15, cleaned_count - 1))
            except Exception:
                pass

        Path(output_cleaned_path).parent.mkdir(parents=True, exist_ok=True)
        o3d.io.write_point_cloud(Path(output_cleaned_path), cleaned_pcd, write_ascii=False)

        stats = Open3DService.get_point_cloud_stats(cleaned_pcd)
        return {
            "original_point_count": orig_count,
            "cleaned_point_count": cleaned_count,
            "outliers_removed": orig_count - cleaned_count,
            "cleaned_file_path": str(output_cleaned_path),
            **stats
        }

    @staticmethod
    def reconstruct_poisson_mesh(
        input_pcd_path: Path | str,
        output_mesh_path: Path | str,
        depth: int = 9,
        density_quantile: float = 0.05,
        target_triangles: int = 50000
    ) -> Dict[str, Any]:
        """
        Generates 3D Poisson surface reconstruction, trims low-density artifacts,
        simplifies the mesh using quadric decimation, and computes vertex normals.
        """
        pcd = Open3DService.load_point_cloud(input_pcd_path)

        if not pcd.has_normals():
            bbox = pcd.get_axis_aligned_bounding_box()
            extent_diag = float(np.linalg.norm(bbox.get_extent()))
            adaptive_radius = max(0.1, extent_diag * 0.05) if extent_diag > 0 else 0.1
            pcd.estimate_normals(
                search_param=o3d.geometry.KDTreeSearchParamHybrid(radius=adaptive_radius, max_nn=min(30, len(pcd.points)))
            )
            try:
                if len(pcd.points) >= 15:
                    pcd.orient_normals_consistent_tangent_plane(k=min(15, len(pcd.points) - 1))
            except Exception:
                pass

        # Screened Poisson Surface Reconstruction
        mesh, densities = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(
            pcd, depth=depth
        )

        densities_arr = np.asarray(densities)
        if len(densities_arr) > 0 and density_quantile > 0:
            # Filter low density boundary / hallucinated vertices (only if it won't empty the mesh)
            threshold = np.quantile(densities_arr, density_quantile)
            vertices_to_remove = densities_arr < threshold
            if not np.all(vertices_to_remove):
                mesh.remove_vertices_by_mask(vertices_to_remove)

        raw_vertex_count = len(mesh.vertices)
        raw_triangle_count = len(mesh.triangles)

        # Quadric decimation mesh simplification
        if target_triangles and raw_triangle_count > target_triangles and not mesh.is_empty():
            mesh = mesh.simplify_quadric_decimation(target_number_of_triangles=target_triangles)

        if not mesh.is_empty():
            mesh.remove_degenerate_triangles()
            mesh.remove_duplicated_triangles()
            mesh.remove_duplicated_vertices()
            mesh.remove_non_manifold_edges()
            mesh.compute_vertex_normals()

        Path(output_mesh_path).parent.mkdir(parents=True, exist_ok=True)
        o3d.io.write_triangle_mesh(Path(output_mesh_path), mesh, write_ascii=False)

        bbox = mesh.get_axis_aligned_bounding_box()
        bounds_min = bbox.get_min_bound().tolist()
        bounds_max = bbox.get_max_bound().tolist()

        return {
            "vertex_count": len(mesh.vertices),
            "triangle_count": len(mesh.triangles),
            "raw_vertex_count": raw_vertex_count,
            "raw_triangle_count": raw_triangle_count,
            "mesh_path": str(output_mesh_path),
            "has_vertex_normals": mesh.has_vertex_normals(),
            "has_vertex_colors": mesh.has_vertex_colors(),
            "bounds_min": [round(x, 4) for x in bounds_min],
            "bounds_max": [round(x, 4) for x in bounds_max]
        }

    @staticmethod
    def export_mesh_formats(
        input_mesh_path: Path | str,
        export_base_path: Path | str
    ) -> Dict[str, str]:
        """
        Exports the mesh into standard 3D formats: PLY, OBJ, and GLB.
        Uses Trimesh for standard-compliant GLB export for Three.js.
        """
        base = Path(export_base_path)
        base.parent.mkdir(parents=True, exist_ok=True)

        ply_path = base.with_suffix(".ply")
        obj_path = base.with_suffix(".obj")
        glb_path = base.with_suffix(".glb")

        mesh = o3d.io.read_triangle_mesh(Path(input_mesh_path))
        if mesh.is_empty():
            raise ValueError(f"Mesh at {input_mesh_path} is empty or unreadable.")

        # 1. Export PLY
        o3d.io.write_triangle_mesh(ply_path, mesh, write_ascii=False)

        # 2. Export OBJ
        o3d.io.write_triangle_mesh(obj_path, mesh, write_ascii=True)

        # 3. Export GLB via Trimesh
        vertices = np.asarray(mesh.vertices)
        faces = np.asarray(mesh.triangles)
        vertex_colors = None
        if mesh.has_vertex_colors():
            # Open3D stores float colors [0, 1]
            vertex_colors = (np.asarray(mesh.vertex_colors) * 255).astype(np.uint8)

        vertex_normals = None
        if mesh.has_vertex_normals():
            vertex_normals = np.asarray(mesh.vertex_normals)

        tri_mesh = trimesh.Trimesh(
            vertices=vertices,
            faces=faces,
            vertex_colors=vertex_colors,
            vertex_normals=vertex_normals,
            process=False
        )
        tri_mesh.export(str(glb_path), file_type="glb")

        return {
            "ply": str(ply_path),
            "obj": str(obj_path),
            "glb": str(glb_path)
        }
