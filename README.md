# Reconstruct3D

> **An End-to-End Photogrammetry & 3D Reconstruction Platform** powered by **FastAPI**, **Three.js**, **OpenCV**, **Open3D**, and **React 19**.

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19.0-61DAFB.svg)](https://react.dev/)
[![Three.js](https://img.shields.io/badge/Three.js-WebGL-black.svg)](https://threejs.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-5C3EE8.svg)](https://opencv.org/)
[![Open3D](https://img.shields.io/badge/Open3D-3D%20Processing-lightgrey.svg)](http://www.open3d.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## Table of Contents

- [Overview](#overview)
- [Why It Is Implemented](#why-it-is-implemented)
- [Where It Is Used](#where-it-is-used)
- [Applications](#applications)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Project Structure](#project-structure)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [1. Backend Setup](#1-backend-setup)
  - [2. Frontend Setup](#2-frontend-setup)
  - [3. Running Tests](#3-running-tests)
- [Deployment Guide (Docker & Render)](#deployment-guide-docker--render)
  - [Option A: Docker Container (Recommended)](#option-a-docker-container-recommended)
  - [Option B: Unified Render Web Service](#option-b-unified-render-web-service)
  - [Option C: Split Deployment (Vercel Frontend + Render Backend)](#option-c-split-deployment-vercel-frontend--render-backend)
- [API Reference](#api-reference)
- [Configuration & Environment Variables](#configuration--environment-variables)
- [License](#license)

---

## Overview

**Reconstruct3D** transforms collections of 2D photographs into solid, textured, and interactive 3D digital models. Built with a dual-engine architecture, it caters both to resource-constrained environments (such as free-tier cloud containers and low-spec laptops) and high-fidelity photogrammetry workflows:

1. **Local Pure-CPU Visual Hull Engine**: Synthesizes watertight 3D models and point clouds using multi-view silhouette analysis, adaptive CLAHE contrast, and direct UV texture projection in seconds with zero external dependencies.
2. **Free Cloud AI 3D Engine**: Integrates 100% free open-source Hugging Face Spaces (`tencent/Hunyuan3D-2`, `frogleo/Image-to-3D`, and `VAST-AI/TripoSG`) to synthesize textured 3D GLB meshes from 1–6 photographs with zero paid credits.
3. **Traditional Photogrammetry Pipeline**: Full Structure-from-Motion (SfM), Multi-View Stereo (COLMAP CUDA PatchMatch or automatic pure-CPU OpenCV StereoSGBM fallback via `CPUDenseService`), Open3D outlier cleaning, and Screened Poisson Surface Reconstruction.

---

## Why It Is Implemented

Reconstruct3D is designed to make 3D surface scanning accessible on standard student laptops, classrooms, and lightweight cloud containers without dedicated GPUs or hardware scanners:

1. **No Expensive LiDAR or Laser Rigs Needed**: Replaces specialized depth-sensing hardware with standard overlapping RGB camera photos from any phone or webcam.
2. **Eliminates NVIDIA CUDA GPU Lock-In**: COLMAP's native PatchMatch dense step requires CUDA. Reconstruct3D automatically falls back to pure-CPU epipolar rectification and `StereoSGBM` dense matching (`CPUDenseService`) for multi-view scenes, plus a pure-CPU Visual Hull / free Cloud AI engine for 1–6 photo objects.
3. **Early Input Screening Prevents Broken Calibrations**: Blurry, dark, low-resolution, or duplicated photos are flagged with Laplacian variance, illumination stats, and SHA-256 hashing *before* heavy SfM math runs.
4. **Automatic Upright Orientation & 360° Closure**: Converts OpenCV camera poses (`-R[1, :]`) into WebGL `+Y-up` display coordinates so models never render upside down, and applies symmetric rear closure for complete 360° inspection.
5. **Low-Memory Reliability (`8 GB` Laptops / `512 MB` Containers)**: Streams uploads in `64 KB` chunks, runs `CV_32F` downsampled OpenCV previews, and uses SQLite WAL concurrency (`database.py`) so UI requests never block behind background worker threads.

---

## Where It Is Used

Each algorithm and engineering layer is wired to a dedicated module across the backend API and React WebGL studio:

| Component / Technique | Why It Is Implemented | Where It Is Used |
|---|---|---|
| **SQLite WAL & Session Pool** | Prevents database locks during concurrent uploads, polling, and background reconstruction | `backend/database.py`, `backend/models.py` |
| **64 KB Streaming & SHA-256** | Prevents RAM spikes on multi-photo uploads and skips duplicate frames | `backend/routers/images.py`, `backend/services/file_service.py` |
| **Laplacian Blur & SIFT + RANSAC** | Detects out-of-focus/dark captures and verifies geometric keypoint correspondences | `backend/services/cv_service.py`, `frontend/src/pages/ImageAnalysis.jsx`, `frontend/src/components/FeatureMatchViewer.jsx` |
| **COLMAP SfM + Pure-CPU StereoSGBM** | Calibrates camera poses and computes dense 3D depth on CPU-only laptops | `backend/services/colmap_service.py`, `backend/services/cpu_dense_service.py` |
| **Visual Hull & Cloud AI 3D** | Fast 1–6 photo object meshing via CLAHE + Otsu silhouettes or free Hugging Face Spaces | `backend/services/local_3d_engine.py`, `backend/services/cloud_3d_service.py`, `backend/services/job_manager.py` |
| **+Y Alignment & Poisson Meshing** | Orients clouds upright, removes outliers, and exports PLY/OBJ/GLB surfaces | `backend/services/open3d_service.py` |
| **Interactive 3D Viewport & Mobile AR** | 60 FPS Three.js inspection, wireframe toggle, and LAN QR WebXR / Quick Look AR | `frontend/src/components/Viewer3D.jsx`, `frontend/src/components/MobileARModal.jsx`, `frontend/src/pages/ModelViewerPage.jsx` |

---

## Applications

- **Digital Heritage & Architectural Preservation**: Digitize historical buildings, sculptures, monuments, and stone facades into archival `PLY`, `OBJ`, and `GLB` 3D assets from handheld multi-view photographs.
- **Computer Graphics & Image Processing Education (`CSU502`)**: Serves as an interactive teaching platform demonstrating synthetic pinhole cameras, 2D/3D homogeneous transformations, GUI controls, Laplacian/Sobel edge filters, SIFT + RANSAC epipolar geometry, StereoSGBM disparity, and Poisson surface reconstruction.
- **E-Commerce & Product Visualization**: Turn 1–6 product photos into interactive WebGL previews and zero-install smartphone AR experiences (`Google Scene Viewer` / `Apple Quick Look`).
- **3D Prototyping, Animation & Game Workflows**: Export manifold-cleaned `.glb` and `.obj` geometry directly into Three.js, Blender, Unity, or Unreal Engine pipelines.
- **Field Documentation on Everyday Hardware**: Run portable, containerized Docker or local offline reconstructions on standard CPU laptops without cloud GPU credits.

---

## Key Features

- **Interactive 3D Web Viewer (WebGL)**:
  - Inspect dense point clouds and textured polygon meshes directly in the browser at 60 FPS using **Three.js** and **React Three Fiber**.
  - Supports Stanford PLY point clouds, textured OBJ, and glTF/GLB models.
  - Interactive studio controls: OrbitControls, dynamic lighting, wireframe toggles, camera view presets (Top, Front, Isometric), normal calculation, and point size adjustments.
  - **Zero GPU Memory Leaks**: Automatic WebGL buffer geometry and material disposal on model change and unmount.

- **Mobile Augmented Reality (AR) via QR Code**:
  - Instantly project reconstructed 3D assets into the physical room through smartphone cameras.
  - Generates dynamic QR codes configured with automatic Wi-Fi LAN IP detection for seamless local testing.
  - Native WebXR / Google Scene Viewer on Android and Apple Quick Look (`.usdz`) on iOS without requiring app installations.

- **Computer Vision Diagnostics**:
  - Image quality screening: Laplacian variance sharpness (blur detection), scene illumination, contrast, and resolution verification.
  - Scale-Invariant Feature Transform (SIFT) keypoint extraction.
  - Pairwise FLANN/KNN matching with Lowe's ratio test ($d_1 / d_2 < 0.75$).
  - Epipolar geometric verification via Fundamental Matrix RANSAC with interactive side-by-side match visualization.

- **Real-Time WebSocket Terminal**:
  - Live execution log and stage progress broadcasting from background worker threads directly to the frontend console terminal.

- **Cloud-Resilient & Memory-Safe Architecture**:
  - **SQLite Write-Ahead Logging (WAL)**: `PRAGMA journal_mode=WAL` with a 30-second busy timeout enables non-blocking concurrent reads and background worker writes.
  - **Chunked Image Streaming**: Saves uploads in 64 KB chunks, keeping memory overhead under 64 KB and preventing 512 MB Out-Of-Memory (OOM) crashes on Render free tier.
  - **Self-Healing Storage Sync**: Automatically detects and re-registers workspaces upon container restarts.

---

## System Architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│                        React 19 SPA (Frontend)                         │
│  ┌───────────────────┐  ┌───────────────────┐  ┌────────────────────┐  │
│  │   Dashboard /     │  │   Interactive     │  │  Mobile AR Modal   │  │
│  │  Project Manager  │  │ 3D Viewer (Three) │  │  (WebXR / QR Code) │  │
│  └─────────┬─────────┘  └─────────▲─────────┘  └─────────▲──────────┘  │
└────────────┼──────────────────────┼──────────────────────┼─────────────┘
             │ HTTP / Multipart     │ Stream PLY / GLB     │ LAN URL
             ▼                      │                      │
┌───────────────────────────────────┴──────────────────────┴─────────────┐
│                         FastAPI Backend                                │
│                                                                        │
│  ┌────────────────────┐   ┌────────────────────┐   ┌─────────────────┐ │
│  │  Image Ingestion   │──▶│  CV Diagnostics &  │──▶│ Reconstruction  │ │
│  │  (Chunked Stream)  │   │   SIFT Matching    │   │   Dispatcher    │ │
│  └────────────────────┘   └────────────────────┘   └────────┬────────┘ │
│                                                             │          │
│            ┌────────────────────────────────────────────────┴──┐       │
│            ▼                                                   ▼       │
│  ┌───────────────────────┐                           ┌───────────────┐ │
│  │   Local 3D Engine     │                           │  Free Cloud AI  │ │
│  │  (Visual Hull / CPU   │                           │  (Hunyuan3D-2 / │ │
│  │   & COLMAP/Stereo)    │                           │   TripoSG / HF) │ │
│  │  • CLAHE & SIFT       │                           └───────┬───────┘ │
│  │  • CPU Dense SGBM     │                                   │         │
│  └──────────┬────────────┘                                   │         │
│             │                                                │         │
│             └───────────────────────┬────────────────────────┘         │
│                                     ▼                                  │
│                       ┌───────────────────────────┐                    │
│                       │   Artifacts Generation    │                    │
│                       │    (GLB / PLY / Poses)    │                    │
│                       └─────────────┬─────────────┘                    │
│                                     ▼                                  │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ SQLite Database (WAL Mode)  +  Local Disk Storage (storage/)     │  │
│  └──────────────────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
E:\Cgip_Project\
├── backend/                        # FastAPI Backend Application
│   ├── routers/                    # Modular API route controllers
│   │   ├── projects.py             # Project lifecycle & CRUD endpoints
│   │   ├── images.py               # Chunked image uploads & CV validation
│   │   ├── analysis.py             # Quality diagnostics & angle coverage
│   │   ├── features.py             # SIFT matching & epipolar visualizations
│   │   ├── reconstruct.py          # 3D pipeline trigger, cancel & status
│   │   ├── models_3d.py            # Artifact retrieval & download endpoints
│   │   ├── websocket.py            # Real-time WebSocket connection router
│   │   └── settings_router.py      # App settings & API key management
│   ├── services/                   # Business logic and processing engines
│   │   ├── cv_service.py           # SIFT, Laplacian variance & RANSAC matching
│   │   ├── local_3d_engine.py      # Pure-CPU visual hull & UV texture generator
│   │   ├── cloud_3d_service.py     # Free Hugging Face 3D Spaces integration
│   │   ├── cpu_dense_service.py    # Pure-CPU StereoSGBM dense MVS fallback
│   │   ├── gemini_service.py       # Gemini Vision visual grounding & cropping
│   │   ├── open3d_service.py       # Point cloud filtering & Poisson meshing
│   │   ├── colmap_service.py       # COLMAP CLI wrapper (SfM / MVS runner)
│   │   ├── file_service.py         # Directory management & path sanitization
│   │   └── job_manager.py          # Background threading & WebSocket dispatcher
│   ├── config.py                   # Pydantic environment configuration
│   ├── database.py                 # SQLAlchemy engine with SQLite WAL & PRAGMAs
│   ├── main.py                     # Application entrypoint & SPA static server
│   ├── models.py                   # Relational database models (indexed)
│   └── schemas.py                  # Pydantic request and response schemas
│
├── frontend/                       # React 19 + Vite Frontend Application
│   ├── src/
│   │   ├── api/
│   │   │   └── client.js           # Axios instance & dynamic WebSocket resolution
│   │   ├── components/             # Reusable UI & 3D WebGL components
│   │   │   ├── Viewer3D.jsx        # Three.js WebGL canvas for PLY/GLB models
│   │   │   ├── MobileARModal.jsx   # Mobile AR QR code generator & WebXR handoff
│   │   │   ├── DropzoneUpload.jsx  # Drag-and-drop multi-file uploader
│   │   │   ├── FeatureMatchViewer.jsx # Epipolar feature correspondence viewer
│   │   │   ├── CoverageRadar.jsx   # Radial camera orientation visualizer
│   │   │   ├── TerminalLogs.jsx    # Live WebSocket execution terminal
│   │   │   ├── Navbar.jsx          # Top navigation bar
│   │   │   ├── Sidebar.jsx         # Project stage navigation sidebar
│   │   │   ├── TempleHeroScene.jsx # 3D stylized temple canvas on Dashboard
│   │   │   └── WebcamCapture.jsx   # Direct browser camera snapshot capture
│   │   ├── pages/                  # Application views / routes
│   │   │   ├── Dashboard.jsx       # Workspace summary, statistics & recent scans
│   │   │   ├── NewProject.jsx      # Project creation form
│   │   │   ├── ImageAcquisition.jsx# Upload management & thumbnail gallery
│   │   │   ├── ImageAnalysis.jsx   # Blur, brightness & camera coverage report
│   │   │   ├── ReconstructionStudio.jsx # 3D pipeline execution & live terminal
│   │   │   ├── ModelViewerPage.jsx # Full-screen 3D model inspection & export
│   │   │   ├── MobileARViewer.jsx  # Standalone mobile model-viewer AR page
│   │   │   ├── SettingsPage.jsx    # Hardware limits & AI credentials config
│   │   │   └── AboutPage.jsx       # Educational documentation & pipeline guide
│   │   ├── App.jsx                 # Route definitions & layout wrappers
│   │   └── main.jsx                # React DOM mount entrypoint
│   ├── package.json                # Frontend dependencies & npm scripts
│   └── vite.config.js              # Vite bundler configuration & dev proxies
│
├── storage/                        # Persistent project data (ignored by git)
│   └── projects/                   # Workspaces indexed by project UUID
│       └── <project_id>/
│           ├── source_images/      # Uploaded camera photographs
│           ├── processed_images/   # Resized/denoised working copies
│           ├── feature_analysis/   # Pairwise epipolar feature match images
│           ├── colmap/             # COLMAP database, sparse & dense workspaces
│           ├── point_clouds/       # Reconstructed PLY clouds (sparse, dense, cleaned)
│           ├── meshes/             # Reconstructed Poisson surface meshes
│           └── exports/            # Standard 3D export assets (GLB, OBJ, PLY)
│
├── tests/                          # Automated backend test suite
│   ├── test_api.py                 # REST endpoint & status verification tests
│   ├── test_cloud_and_local_pipeline.py # 3D engine dispatching tests
│   ├── test_cv_features.py         # SIFT extraction & Laplacian sharpness tests
│   ├── test_gemini_coverage.py     # Gemini Vision integration tests
│   └── test_open3d_processing.py   # Point cloud filtering & Poisson tests
│
├── requirements.txt                # Python backend dependencies
└── README.md                       # Project documentation
```

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Backend Framework** | [FastAPI](https://fastapi.tiangolo.com/), [Uvicorn](https://www.uvicorn.org/) |
| **Database & ORM** | [SQLAlchemy 2.0](https://www.sqlalchemy.org/), [SQLite](https://www.sqlite.org/) with WAL mode |
| **Computer Vision** | [OpenCV](https://opencv.org/) (SIFT, Laplacian, RANSAC, CLAHE), [NumPy](https://numpy.org/) |
| **3D Geometry & Meshing** | [Open3D](http://www.open3d.org/), [Trimesh](https://trimesh.org/), [COLMAP](https://colmap.github.io/) |
| **Cloud AI 3D Engines** | [Hugging Face Spaces](https://huggingface.co/) (`tencent/Hunyuan3D-2`, `frogleo/Image-to-3D`, `VAST-AI/TripoSG` — 100% Free), [Google Gemini Vision](https://ai.google.dev/) |
| **Frontend Framework** | [React 19](https://react.dev/), [Vite](https://vitejs.dev/) |
| **3D WebGL Rendering** | [Three.js](https://threejs.org/), [@react-three/fiber](https://docs.pmnd.rs/react-three-fiber), [@react-three/drei](https://github.com/pmndrs/drei) |
| **Mobile AR & QR** | [@google/model-viewer](https://modelviewer.dev/), [qrcode](https://www.npmjs.com/package/qrcode) |
| **Styling & Icons** | [Tailwind CSS](https://tailwindcss.com/), [Lucide React](https://lucide.dev/) |

---

## Getting Started

### Prerequisites

- **Python 3.10 to 3.12**
- **Node.js 18+** & npm
- *(Optional)* COLMAP for traditional large-scale multi-view stereo photogrammetry.

---

### 1. Backend Setup

```bash
# Clone the repository
git clone https://github.com/Sujayhs07/Reconstruct3D.git
cd Reconstruct3D

# Create and activate a Python virtual environment
python -m venv .venv

# On Windows:
.venv\Scripts\activate

# On Linux / macOS:
source .venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Start the FastAPI development server
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

The interactive Swagger API documentation will be available at:
`http://localhost:8000/docs`

---

### 2. Frontend Setup

In a separate terminal window:

```bash
# Navigate to the frontend directory
cd frontend

# Install JavaScript dependencies
npm install

# Start the Vite development server
npm run dev
```

The web application will open at:
`http://localhost:5173`

---

### 3. Running Tests

Run the automated pytest test suite to verify all backend computer vision, database, and reconstruction endpoints:

```bash
# From the repository root (with .venv activated)
python -m pytest tests/ -v
```

To verify the frontend production build:

```bash
npm run build --prefix frontend
```

---

## Deployment Guide (Docker & Render)

### Option A: Docker Container (Recommended)

A multi-stage `Dockerfile` (Node 22 frontend build + Python 3.12 runtime with native `colmap`, OpenCV, and Open3D libraries) and `docker-compose.yml` are included:

```bash
# Build and start the full-stack container (port 8000)
docker compose up --build -d

# Or build and run directly with Docker CLI:
docker build -t reconstruct3d:latest .
docker run -d --name reconstruct3d -p 8000:8000 -v $(pwd)/data:/app/data -v $(pwd)/storage:/app/storage reconstruct3d:latest
```

Then open `http://localhost:8000` (health check: `http://localhost:8000/api/health`).

---

### Option B: Unified Render Web Service

You can deploy both the FastAPI backend and compiled React SPA on a single Render Web Service. This eliminates cross-origin (CORS) complications and operates within Render's free tier.

1. **Create a new Web Service** on [Render](https://render.com) and link your GitHub repository.
2. Configure the service settings:
   - **Environment**: `Python`
   - **Branch**: `main`
   - **Build Command**:
     ```bash
     pip install -r requirements.txt && npm install --prefix frontend && npm run build --prefix frontend
     ```
   - **Start Command**:
     ```bash
     uvicorn backend.main:app --host 0.0.0.0 --port $PORT
     ```
3. **Environment Variables**:
   - `PORT`: `10000` (Render sets this automatically)
   - *(Optional)* `HF_TOKEN`: Free Hugging Face Read token to increase ZeroGPU quota on 3D Spaces.
   - *(Optional)* `GEMINI_API_KEY`: Your Google Gemini API key for smart visual grounding.

Render will build both the frontend and backend, serving the entire application from a single URL!

---

### Option C: Split Deployment (Vercel Frontend + Render Backend)

If you prefer hosting the React frontend on **Vercel** and the FastAPI backend on **Render**:

1. **Deploy Backend on Render**:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
   - Note down your backend URL (e.g., `https://reconstruct3d-api.onrender.com`).
2. **Deploy Frontend on Vercel**:
   - Root Directory: `frontend`
   - Environment Variable:
     - `VITE_API_BASE_URL`: `https://reconstruct3d-api.onrender.com/api`
   - Framework Preset: `Vite`

The frontend client dynamically uses `VITE_API_BASE_URL` and converts `https://` to `wss://` for real-time WebSocket terminal logs.

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Health check & system diagnostics |
| `GET` | `/api/network-info` | Returns local LAN IP for Mobile AR QR generation |
| `GET` | `/api/projects` | List all projects with thumbnail & status |
| `POST` | `/api/projects` | Create a new project workspace |
| `GET` | `/api/projects/{id}` | Get detailed project metrics & status |
| `DELETE` | `/api/projects/{id}` | Delete project, records, and files |
| `POST` | `/api/projects/{id}/images` | Upload photographs (chunked streaming) |
| `GET` | `/api/projects/{id}/analysis` | Image quality diagnostics (sharpness, blur) |
| `GET` | `/api/projects/{id}/analysis/coverage`| 360-degree radial camera orientation analysis |
| `POST` | `/api/projects/{id}/features` | Extract SIFT matches between image pairs |
| `POST` | `/api/projects/{id}/reconstruct` | Start 3D reconstruction in background worker |
| `POST` | `/api/projects/{id}/cancel` | Abort in-flight reconstruction job |
| `GET` | `/api/projects/{id}/status` | Query active stage, progress & counts |
| `GET` | `/api/projects/{id}/models` | List generated 3D models (PLY, OBJ, GLB) |
| `GET` | `/api/projects/{id}/models/download/{file}` | Download 3D point cloud or mesh |
| `WS` | `/ws/projects/{id}` | WebSocket stream for live logs & progress |
| `GET` | `/api/settings` | Get hardware limits & AI engine configuration |
| `POST` | `/api/settings` | Update hardware limits & API keys |

---

## Configuration & Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./data/reconstruct3d.db` | SQLAlchemy connection string |
| `STORAGE_DIR` | `./storage` | Directory where uploaded images & models are stored |
| `COLMAP_PATH` | `colmap` | Path to COLMAP binary (`tools/colmap/COLMAP.bat` if present) |
| `MAX_IMAGE_UPLOAD_SIZE_MB` | `50` | Maximum file size per individual photo |
| `HF_TOKEN` | `""` | Optional free Hugging Face token for higher ZeroGPU quota |
| `GEMINI_API_KEY` | `""` | Optional Gemini API key for visual object detection |
| `VITE_API_BASE_URL` | `"/api"` | Frontend API URL override for split deployments |

---

## License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.
