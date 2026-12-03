import React from 'react';
import {
  Info,
  Box,
  Cpu,
  Sparkles,
  Layers,
  ShieldCheck,
  CheckCircle2,
  BookOpen,
  Camera,
  GraduationCap
} from 'lucide-react';

export default function AboutPage() {
  return (
    <div className="p-4 sm:p-6 lg:p-8 w-full space-y-4 sm:space-y-6 select-none">
      {/* Page Header */}
      <div className="border-b border-zinc-800 pb-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2.5 m-0 tracking-tight">
            <Info className="w-5 h-5 text-blue-400" />
            <span>About Reconstruct3D</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Computer Graphics and Image Processing (CGIP) Mini Project — Photogrammetry architecture, mathematical foundations, and system reference.
          </p>
        </div>

        <div className="inline-flex items-center space-x-2 px-3 py-1.5 rounded-lg bg-blue-500/10 border border-blue-500/20 text-blue-300 text-xs font-mono shrink-0">
          <GraduationCap className="w-4 h-4 text-blue-400" />
          <span>CGIP Academic Mini Project</span>
        </div>
      </div>

      {/* Academic Abstract / Problem & Solution Summary */}
      <div className="rounded-xl surface-panel p-5 border border-white/[0.08] grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
        <div className="space-y-1">
          <div className="text-zinc-200 font-semibold flex items-center space-x-1.5">
            <Box className="w-3.5 h-3.5 text-blue-400" />
            <span>Objective</span>
          </div>
          <p className="text-zinc-400 text-[11px] leading-relaxed">
            Reconstruct accurate, watertight, textured 3D digital models directly from standard 2D smartphone or webcam photographs without specialized LiDAR hardware.
          </p>
        </div>

        <div className="space-y-1">
          <div className="text-zinc-200 font-semibold flex items-center space-x-1.5">
            <Layers className="w-3.5 h-3.5 text-indigo-400" />
            <span>Dual-Mode Architecture</span>
          </div>
          <p className="text-zinc-400 text-[11px] leading-relaxed">
            Automatically adapts to input scale: runs free Cloud AI / Visual Hull synthesis for 1–6 photos, and full COLMAP SfM + CPU Dense Stereo MVS + Open3D meshing for 7+ multi-view datasets.
          </p>
        </div>

        <div className="space-y-1">
          <div className="text-zinc-200 font-semibold flex items-center space-x-1.5">
            <Sparkles className="w-3.5 h-3.5 text-emerald-400" />
            <span>Real-Time Visualization & AR</span>
          </div>
          <p className="text-zinc-400 text-[11px] leading-relaxed">
            Streams real-time reconstruction telemetry over WebSockets, renders interactive WebGL meshes/point clouds via Three.js, and exports to Mobile AR (WebXR & Apple Quick Look) via QR code.
          </p>
        </div>
      </div>

      {/* Balanced Two-Column Technical Documentation Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column (7 cols): Pipeline Stages & Mathematical Formulations */}
        <div className="lg:col-span-7 space-y-6">
          {/* Architecture Overview */}
          <div className="rounded-xl surface-panel p-6 space-y-4 border border-white/[0.08]">
            <div className="space-y-1">
              <h2 className="text-sm font-semibold text-zinc-100 flex items-center space-x-2 m-0 tracking-tight">
                <BookOpen className="w-4 h-4 text-blue-400" />
                <span>Photogrammetry & Image Processing Pipeline</span>
              </h2>
              <p className="text-xs text-zinc-400 leading-relaxed">
                Every uploaded image passes through deterministic Computer Vision quality screening, geometric correspondence, and 3D surface synthesis stages:
              </p>
            </div>

            <div className="space-y-3 pt-1 text-xs">
              <div className="p-3.5 rounded-lg bg-zinc-950/80 border border-zinc-800/80 space-y-1">
                <div className="font-semibold text-zinc-200 flex items-center space-x-2">
                  <span className="w-5 h-5 rounded bg-zinc-900 border border-zinc-700/60 flex items-center justify-center text-[10px] font-mono text-blue-400">01</span>
                  <span>Image Quality Screening & SIFT Feature Extraction</span>
                </div>
                <p className="text-zinc-400 text-[11px] leading-relaxed pl-7">
                  Screens uploads via Laplacian variance sharpness, exposure brightness, contrast, and SHA-256 deduplication. Builds a Difference-of-Gaussians (DoG) scale-space pyramid to extract 128-dimensional scale- and rotation-invariant SIFT descriptors.
                </p>
              </div>

              <div className="p-3.5 rounded-lg bg-zinc-950/80 border border-zinc-800/80 space-y-1">
                <div className="font-semibold text-zinc-200 flex items-center space-x-2">
                  <span className="w-5 h-5 rounded bg-zinc-900 border border-zinc-700/60 flex items-center justify-center text-[10px] font-mono text-indigo-400">02</span>
                  <span>Exhaustive Matching & RANSAC Epipolar Verification</span>
                </div>
                <p className="text-zinc-400 text-[11px] leading-relaxed pl-7">
                  Performs k-nearest neighbors matching with Lowe's ratio test (threshold 0.75) to reject ambiguous descriptors. Estimates the Fundamental Matrix using 8-point RANSAC to prune outlier correspondences violating epipolar constraints.
                </p>
              </div>

              <div className="p-3.5 rounded-lg bg-zinc-950/80 border border-zinc-800/80 space-y-1">
                <div className="font-semibold text-zinc-200 flex items-center space-x-2">
                  <span className="w-5 h-5 rounded bg-zinc-900 border border-zinc-700/60 flex items-center justify-center text-[10px] font-mono text-sky-400">03</span>
                  <span>Incremental Structure from Motion (SfM) / Cloud AI</span>
                </div>
                <p className="text-zinc-400 text-[11px] leading-relaxed pl-7">
                  For 7+ multi-view images, COLMAP estimates intrinsic/extrinsic camera poses and triangulates sparse 3D points with non-linear Bundle Adjustment. For 1–6 quick captures, integrates 100% free Hugging Face 3D Spaces (Hunyuan3D-2, Image-to-3D, TripoSG) with pure-CPU Visual Hull fallback.
                </p>
              </div>

              <div className="p-3.5 rounded-lg bg-zinc-950/80 border border-zinc-800/80 space-y-1">
                <div className="font-semibold text-zinc-200 flex items-center space-x-2">
                  <span className="w-5 h-5 rounded bg-zinc-900 border border-zinc-700/60 flex items-center justify-center text-[10px] font-mono text-emerald-400">04</span>
                  <span>Multi-View Stereo (PatchMatch & CPU Dense SGBM)</span>
                </div>
                <p className="text-zinc-400 text-[11px] leading-relaxed pl-7">
                  Undistorts images to pinhole geometry. Uses CUDA PatchMatchStereo when an NVIDIA GPU is present, or automatically runs OpenCV rectified StereoSGBM with Sobel photometric filtering and adaptive scene-scale depth fusion on CPU.
                </p>
              </div>

              <div className="p-3.5 rounded-lg bg-zinc-950/80 border border-zinc-800/80 space-y-1">
                <div className="font-semibold text-zinc-200 flex items-center space-x-2">
                  <span className="w-5 h-5 rounded bg-zinc-900 border border-zinc-700/60 flex items-center justify-center text-[10px] font-mono text-purple-400">05</span>
                  <span>Open3D Cleaning, Poisson Meshing & Multi-Format Export</span>
                </div>
                <p className="text-zinc-400 text-[11px] leading-relaxed pl-7">
                  Removes noise via Statistical Outlier Removal (k=20, std=2.0), computes consistent tangent-plane normals, solves Screened Poisson Surface Reconstruction (octree depth 9), simplifies via Quadric Error Metric decimation (~50k triangles), and exports PLY, OBJ, and GLB.
                </p>
              </div>
            </div>
          </div>

          {/* Mathematical Formulations */}
          <div className="rounded-xl surface-panel p-6 space-y-4 border border-white/[0.08]">
            <h3 className="text-sm font-semibold text-zinc-100 flex items-center space-x-2 m-0 tracking-tight">
              <Cpu className="w-4 h-4 text-indigo-400" />
              <span>Core Mathematical Formulations (CGIP Foundations)</span>
            </h3>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs font-mono">
              <div className="p-3 bg-zinc-950/80 border border-zinc-800/80 rounded-lg space-y-1">
                <span className="text-zinc-500 block text-[10px] uppercase">Epipolar Constraint</span>
                <span className="text-blue-400 font-bold block text-sm">x'^T · F · x = 0</span>
                <p className="text-zinc-400 text-[11px] font-sans">
                  Relates corresponding 2D image points across views via the rank-2 Fundamental Matrix F.
                </p>
              </div>

              <div className="p-3 bg-zinc-950/80 border border-zinc-800/80 rounded-lg space-y-1">
                <span className="text-zinc-500 block text-[10px] uppercase">Bundle Adjustment</span>
                <span className="text-indigo-400 font-bold block text-sm">min Σ ||x_ij - π(P_i, X_j)||²</span>
                <p className="text-zinc-400 text-[11px] font-sans">
                  Jointly refines camera poses P_i and 3D points X_j by minimizing 2D reprojection error.
                </p>
              </div>

              <div className="p-3 bg-zinc-950/80 border border-zinc-800/80 rounded-lg space-y-1">
                <span className="text-zinc-500 block text-[10px] uppercase">Stereo Depth Triangulation</span>
                <span className="text-emerald-400 font-bold block text-sm">Z = (f · B) / d</span>
                <p className="text-zinc-400 text-[11px] font-sans">
                  Computes dense 3D depth Z from rectified focal length f, baseline B, and SGBM disparity d.
                </p>
              </div>

              <div className="p-3 bg-zinc-950/80 border border-zinc-800/80 rounded-lg space-y-1">
                <span className="text-zinc-500 block text-[10px] uppercase">Poisson Surface & Sharpness</span>
                <span className="text-purple-400 font-bold block text-sm">Δχ = ∇ · V  |  Var(∇²I)</span>
                <p className="text-zinc-400 text-[11px] font-sans">
                  Solves the indicator function χ from oriented normals V, and scores focus via Laplacian variance.
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Right Column (5 cols): System Stack, Academic Highlights & Field Capture Guide */}
        <div className="lg:col-span-5 space-y-6">
          {/* Engineering Stack Specifications */}
          <div className="rounded-xl surface-panel p-6 space-y-4 border border-white/[0.08]">
            <h3 className="text-sm font-semibold text-zinc-100 flex items-center space-x-2 m-0 tracking-tight">
              <ShieldCheck className="w-4 h-4 text-emerald-400" />
              <span>Verified Technology Stack</span>
            </h3>

            <div className="space-y-2.5 text-xs font-mono">
              <div className="flex items-center justify-between p-2.5 rounded bg-zinc-950/80 border border-zinc-800/80">
                <span className="text-zinc-400">Frontend SPA</span>
                <span className="text-zinc-200">React 19 · Vite 8 · Tailwind</span>
              </div>

              <div className="flex items-center justify-between p-2.5 rounded bg-zinc-950/80 border border-zinc-800/80">
                <span className="text-zinc-400">3D WebGL & AR</span>
                <span className="text-zinc-200">Three.js 0.187 · R3F · WebXR</span>
              </div>

              <div className="flex items-center justify-between p-2.5 rounded bg-zinc-950/80 border border-zinc-800/80">
                <span className="text-zinc-400">Backend & Streaming</span>
                <span className="text-zinc-200">FastAPI 0.163 · WebSockets</span>
              </div>

              <div className="flex items-center justify-between p-2.5 rounded bg-zinc-950/80 border border-zinc-800/80">
                <span className="text-zinc-400">Computer Vision</span>
                <span className="text-blue-400">OpenCV 5.1 · NumPy 2.5</span>
              </div>

              <div className="flex items-center justify-between p-2.5 rounded bg-zinc-950/80 border border-zinc-800/80">
                <span className="text-zinc-400">SfM & Dense MVS</span>
                <span className="text-emerald-400">COLMAP 4.2 · CPU StereoSGBM</span>
              </div>

              <div className="flex items-center justify-between p-2.5 rounded bg-zinc-950/80 border border-zinc-800/80">
                <span className="text-zinc-400">3D Geometry & Mesh</span>
                <span className="text-purple-400">Open3D 0.20 · Trimesh 5.2</span>
              </div>

              <div className="flex items-center justify-between p-2.5 rounded bg-zinc-950/80 border border-zinc-800/80">
                <span className="text-zinc-400">Database Persistence</span>
                <span className="text-zinc-200">SQLite 3 (WAL + FK Cascade)</span>
              </div>
            </div>
          </div>

          {/* Academic / Evaluation Highlights */}
          <div className="rounded-xl surface-panel p-6 space-y-4 border border-white/[0.08]">
            <h3 className="text-sm font-semibold text-zinc-100 flex items-center space-x-2 m-0 tracking-tight">
              <GraduationCap className="w-4 h-4 text-indigo-400" />
              <span>Key Engineering & Viva Highlights</span>
            </h3>

            <div className="space-y-2.5 text-xs text-zinc-400 leading-relaxed font-sans">
              <div className="flex items-start space-x-2">
                <CheckCircle2 className="w-4 h-4 text-indigo-400 shrink-0 mt-0.5" />
                <span>
                  <strong className="text-zinc-200">Pure-CPU Dense Stereo:</strong> Automatically bridges hardware gaps by computing calibrated rectified StereoSGBM depth clouds without requiring an NVIDIA CUDA GPU.
                </span>
              </div>

              <div className="flex items-start space-x-2">
                <CheckCircle2 className="w-4 h-4 text-indigo-400 shrink-0 mt-0.5" />
                <span>
                  <strong className="text-zinc-200">Memory-Safe Streaming:</strong> Uploads stream in 64 KB chunks with SHA-256 hashing and downsampled OpenCV previews to stay within 512 MB cloud container limits.
                </span>
              </div>

              <div className="flex items-start space-x-2">
                <CheckCircle2 className="w-4 h-4 text-indigo-400 shrink-0 mt-0.5" />
                <span>
                  <strong className="text-zinc-200">Interactive Graphics Inspection:</strong> Inspect camera pose registration, wireframe topology, vertex normals, and point clouds alongside 3D mesh exports.
                </span>
              </div>

              <div className="flex items-start space-x-2">
                <CheckCircle2 className="w-4 h-4 text-indigo-400 shrink-0 mt-0.5" />
                <span>
                  <strong className="text-zinc-200">Zero-Cost Cloud + Offline AI:</strong> Integrates free public Hugging Face 3D Spaces and Google Gemini Vision angle guidance with full offline fallback.
                </span>
              </div>
            </div>
          </div>

          {/* Photogrammetry Field Capture Protocol */}
          <div className="rounded-xl surface-panel p-6 space-y-4 border border-white/[0.08]">
            <h3 className="text-sm font-semibold text-zinc-100 flex items-center space-x-2 m-0 tracking-tight">
              <Camera className="w-4 h-4 text-blue-400" />
              <span>Acquisition Protocols & Tips</span>
            </h3>

            <div className="space-y-3 text-xs text-zinc-400 leading-relaxed font-sans">
              <div className="flex items-start space-x-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                <span>
                  <strong className="text-zinc-200">Visual Overlap:</strong> Maintain 60%–80% overlap between adjacent photographs for robust SIFT inlier correspondences.
                </span>
              </div>

              <div className="flex items-start space-x-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                <span>
                  <strong className="text-zinc-200">Concentric Elevation Rings:</strong> Capture at least 2 to 3 circular loops around a stationary object (eye-level, 30° elevation, 60° elevation).
                </span>
              </div>

              <div className="flex items-start space-x-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                <span>
                  <strong className="text-zinc-200">Avoid Specular Glare:</strong> Use diffuse ambient light rather than harsh direct flash to preserve natural surface albedo.
                </span>
              </div>

              <div className="flex items-start space-x-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                <span>
                  <strong className="text-zinc-200">Sharp Focus:</strong> Reconstruct3D automatically measures Laplacian variance to flag blurry images during ingest.
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
