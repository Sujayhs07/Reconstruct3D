/**
 * Reconstruction Studio Control Page
 * -----------------------------------
 * Why this matters:
 * This page serves as the mission control center for initiating, monitoring,
 * and reviewing 3D reconstructions:
 * 
 * 1. Pipeline Stages Progress:
 *    - Visually tracks each stage: Validation -> Feature Analysis -> SIFT Matching ->
 *      3D Geometry Reconstruction -> Texture Mapping -> Mesh Finalization.
 * 2. Real-Time Terminal Streaming:
 *    - Connects to the project's WebSocket channel to stream live stdout/stderr log
 *      messages directly into an interactive retro terminal (`<TerminalLogs />`).
 * 3. Reconstruction Parameters:
 *    - Allows customization of Poisson octree depth, mesh triangle decimation,
 *      and dense cloud generation flags.
 * 4. Cancellation & Error Recovery:
 *    - Enables aborting in-flight worker jobs cleanly without corrupting database state.
 */

import React, { useState, useEffect, useRef } from 'react';
import { useParams, useOutletContext, Link } from 'react-router-dom';
import {
  Cpu,
  Play,
  Square,
  Box,
  Check,
  Loader2,
  AlertCircle
} from 'lucide-react';
import {
  startReconstruction,
  cancelReconstruction,
  getReconstructionStatus,
  getReconstructionLogs,
  getAppSettings
} from '../api/client';
import TerminalLogs from '../components/TerminalLogs';
import CoverageRadar from '../components/CoverageRadar';

const PIPELINE_STAGES = [
  { id: 'preprocessing', label: 'Plan & Validation', desc: 'Validating image resolution, clarity & foreground mask' },
  { id: 'feature_extraction', label: 'Feature Analysis', desc: 'Detecting scale-invariant keypoints across all views' },
  { id: 'feature_matching', label: 'Feature Matching & SIFT', desc: 'Lowe\'s ratio test & geometric epipolar verification' },
  { id: 'sparse_sfm', label: '3D Geometry Reconstruction', desc: 'AI Neural Mesh Synthesis & Silhouette Visual Hull' },
  { id: 'dense_mvs', label: 'Texture & Color Mapping', desc: 'High-resolution surface color projection from original photos' },
  { id: 'surface_reconstruction', label: 'Mesh Export & Finalization', desc: 'Watertight polygon mesh & GLB/OBJ/PLY packaging' },
];

export default function ReconstructionStudio() {
  const { id } = useParams();
  const { project, reloadProject } = useOutletContext();

  const [statusData, setStatusData] = useState({
    status: project?.status || 'created',
    active_stage: project?.active_stage || 'idle',
    stage_progress: project?.stage_progress || 0,
    is_running: false,
    registered_image_count: project?.registered_image_count || 0,
    sparse_point_count: project?.sparse_point_count || 0,
    dense_point_count: project?.dense_point_count || 0,
    mesh_vertex_count: project?.mesh_vertex_count || 0,
    mesh_triangle_count: project?.mesh_triangle_count || 0,
    error_message: project?.error_message || null,
  });

  const [initialLogs, setInitialLogs] = useState([]);
  const [runDense, setRunDense] = useState(true);
  const [runMesh, setRunMesh] = useState(true);
  const [poissonDepth, setPoissonDepth] = useState(9);
  const [isStarting, setIsStarting] = useState(false);
  const [errorBanner, setErrorBanner] = useState(null);
  const lastStatusRef = useRef(project?.status);

  useEffect(() => {
    getAppSettings()
      .then((res) => {
        if (res.data?.poisson_depth) {
          setPoissonDepth(Number(res.data.poisson_depth));
        }
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    let interval = null;
    const fetchStatus = async () => {
      try {
        const [stRes, logsRes] = await Promise.all([
          getReconstructionStatus(id),
          getReconstructionLogs(id, 100)
        ]);
        setStatusData(stRes.data);
        setInitialLogs(logsRes.data);
        if (stRes.data.status !== lastStatusRef.current) {
          lastStatusRef.current = stRes.data.status;
          if (reloadProject) reloadProject();
        }
      } catch (err) {
        console.error('Failed to poll status:', err);
      }
    };

    fetchStatus();
    interval = setInterval(fetchStatus, 3000);
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [id]);

  const handleStart = async () => {
    setIsStarting(true);
    setErrorBanner(null);
    try {
      await startReconstruction(id, {
        run_dense: runDense,
        run_mesh: runMesh,
        poisson_depth: poissonDepth,
        decimation_triangles: 50000
      });
      const stRes = await getReconstructionStatus(id);
      setStatusData(stRes.data);
      reloadProject();
    } catch (err) {
      console.error('Start reconstruction failed:', err);
      setErrorBanner(err.response?.data?.detail || err.message || 'Failed to start reconstruction.');
    } finally {
      setIsStarting(false);
    }
  };

  const handleCancel = async () => {
    try {
      await cancelReconstruction(id);
      const stRes = await getReconstructionStatus(id);
      setStatusData(stRes.data);
      reloadProject();
    } catch (err) {
      console.error('Cancel failed:', err);
    }
  };

  const isRunning = statusData.is_running || statusData.status === 'reconstructing';
  const isCompleted = statusData.status === 'completed';

  const activityEvents = [
    {
      role: 'Registered Views',
      desc: `${statusData.registered_image_count || 0} / ${project?.image_count || 0} camera frames aligned`,
      status: (statusData.registered_image_count || 0) > 0 ? 'Done' : 'Waiting'
    },
    {
      role: 'Sparse SfM Cloud',
      desc: `${(statusData.sparse_point_count || 0).toLocaleString()} triangulated 3D keypoints`,
      status: (statusData.sparse_point_count || 0) > 0 ? 'Ready' : 'Pending'
    },
    {
      role: 'Dense MVS Cloud',
      desc: `${(statusData.dense_point_count || 0).toLocaleString()} fused dense surface points`,
      status: runDense ? ((statusData.dense_point_count || 0) > 0 ? 'Ready' : 'Pending') : 'Skipped'
    },
    {
      role: 'Surface Mesh Export',
      desc: `${(statusData.mesh_triangle_count || 0).toLocaleString()} triangles (Depth ${poissonDepth})`,
      status: runMesh ? ((statusData.mesh_triangle_count || 0) > 0 ? 'Exported' : 'Pending') : 'Skipped'
    },
  ];

  return (
    <div className="space-y-4 sm:space-y-6 select-none w-full">
      {/* 1. Header with macOS window control dots matching Image 5 */}
      <div className="rounded-xl surface-panel p-3.5 sm:p-4 flex flex-col xs:flex-row xs:items-center justify-between gap-3 border border-white/[0.08]">
        <div className="flex items-center space-x-2.5 sm:space-x-3.5">
          {/* macOS window dots */}
          <div className="hidden xs:flex items-center space-x-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-red-500/80 inline-block" />
            <span className="w-2.5 h-2.5 rounded-full bg-yellow-500/80 inline-block" />
            <span className="w-2.5 h-2.5 rounded-full bg-green-500/80 inline-block" />
          </div>

          <div className="hidden xs:block h-4 w-[1px] bg-zinc-800" />

          <div className="flex items-center space-x-2 text-xs">
            <span className="font-semibold text-zinc-100 tracking-tight">Reconstruct3D</span>
            <span className="text-zinc-600">/</span>
            <span className="text-zinc-400 font-mono truncate max-w-[150px] xs:max-w-xs">
              Project: {project?.name || id}
            </span>
          </div>
        </div>

        <div className="flex items-center justify-between xs:justify-end space-x-2 sm:space-x-3 text-xs">
          <div className="flex items-center space-x-1.5 px-2.5 py-1 rounded-md bg-zinc-900 border border-zinc-800 text-emerald-400 font-mono text-[11px]">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
            <span>Live</span>
          </div>

          {!isRunning && !isCompleted && (
            <button
              onClick={handleStart}
              disabled={isStarting}
              className="btn-primary px-3.5 py-1.5 text-xs flex items-center space-x-1.5 shadow-lg shadow-blue-500/20"
            >
              {isStarting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5 fill-current" />}
              <span>Generate 3D Model</span>
            </button>
          )}

          {!isRunning && isCompleted && (
            <button
              onClick={handleStart}
              disabled={isStarting}
              className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-xs font-medium border border-zinc-700 flex items-center space-x-1.5 transition-colors"
            >
              {isStarting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5 fill-current" />}
              <span>Re-generate</span>
            </button>
          )}

          {isRunning && (
            <button
              onClick={handleCancel}
              className="px-3.5 py-1.5 rounded-lg bg-rose-950/60 hover:bg-rose-900/80 border border-rose-800/60 text-rose-300 text-xs font-medium flex items-center space-x-1.5 transition-colors"
            >
              <Square className="w-3.5 h-3.5 fill-current" />
              <span>Cancel Job</span>
            </button>
          )}

          {isCompleted && (
            <Link
              to={`/projects/${id}/models`}
              className="btn-primary px-3.5 py-1.5 text-xs flex items-center space-x-1.5"
            >
              <Box className="w-3.5 h-3.5" />
              <span>Inspect 3D Model</span>
            </Link>
          )}
        </div>
      </div>

      {errorBanner && (
        <div className="p-3.5 rounded-lg bg-rose-950/60 border border-rose-800/60 text-rose-300 text-xs flex items-center space-x-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{errorBanner}</span>
        </div>
      )}

      {/* 360° Angle Coverage & Gemini Missing Angle Guidance */}
      <CoverageRadar
        projectId={id}
        imagesCount={project?.images?.length || 1}
        onProceedToReconstruct={!isRunning ? handleStart : undefined}
      />

      {/* 2. Main Two-Column Pipeline & Activity View matching Image 5 */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left Column: Autonomous Pipeline Vertical Stepper */}
        <div className="lg:col-span-8 rounded-xl surface-panel p-5 border border-white/[0.08] space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="space-y-1">
              <h2 className="text-base font-bold text-zinc-100 tracking-tight m-0">
                Reconstruction Pipeline
              </h2>
              <div className="text-xs font-mono text-zinc-500">
                Validate → SIFT Match → SfM / AI → Dense MVS → Poisson Export
              </div>
            </div>

            <div className="flex items-center space-x-2 text-[11px] font-mono">
              <label className="flex items-center space-x-1.5 px-2.5 py-1 rounded bg-zinc-900 border border-zinc-800 text-zinc-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={runDense}
                  onChange={(e) => setRunDense(e.target.checked)}
                  disabled={isRunning}
                  className="accent-blue-500"
                />
                <span>Dense MVS</span>
              </label>
              <label className="flex items-center space-x-1.5 px-2.5 py-1 rounded bg-zinc-900 border border-zinc-800 text-zinc-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={runMesh}
                  onChange={(e) => setRunMesh(e.target.checked)}
                  disabled={isRunning}
                  className="accent-blue-500"
                />
                <span>Poisson Mesh</span>
              </label>
            </div>
          </div>

          {/* Vertical Stepper List */}
          <div className="space-y-3 pt-1">
            {PIPELINE_STAGES.map((stg, idx) => {
              const stageMap = {
                initialization: 0,
                preprocessing: 0,
                cloud_hf_generation: 3,
                local_reconstruction: 3,
                feature_extraction: 1,
                feature_matching: 2,
                sparse_sfm: 3,
                dense_mvs: 4,
                point_cloud_cleaning: 4,
                surface_reconstruction: 5,
                mesh_export: 5,
                completed: PIPELINE_STAGES.length
              };
              const activeIdx = stageMap[statusData.active_stage] ?? 0;
              const isStageDone = isCompleted || (isRunning && idx < activeIdx);
              const isStageActive = isRunning && idx === activeIdx;

              return (
                <div
                  key={stg.id}
                  className={`p-3.5 rounded-lg border transition-colors flex items-center justify-between ${
                    isStageActive
                      ? 'bg-zinc-900 border-blue-500/60 ring-1 ring-blue-500/20'
                      : isStageDone
                      ? 'bg-zinc-900/50 border-zinc-800/80'
                      : 'bg-zinc-950/40 border-zinc-900 opacity-60'
                  }`}
                >
                  <div className="flex items-center space-x-3.5">
                    {/* Circle Indicator */}
                    <div className="shrink-0">
                      {isStageDone ? (
                        <div className="w-5 h-5 rounded-full bg-emerald-950/60 border border-emerald-500 flex items-center justify-center text-emerald-400">
                          <Check className="w-3 h-3 stroke-[3]" />
                        </div>
                      ) : isStageActive ? (
                        <div className="w-5 h-5 rounded-full bg-blue-950 border-2 border-blue-400 flex items-center justify-center text-blue-400">
                          <span className="w-1.5 h-1.5 rounded-full bg-blue-400 animate-ping" />
                        </div>
                      ) : (
                        <div className="w-5 h-5 rounded-full border border-zinc-700 flex items-center justify-center" />
                      )}
                    </div>

                    <div>
                      <h4 className="text-xs font-semibold text-zinc-100 tracking-tight">
                        {stg.label}
                      </h4>
                      <p className="text-[11px] text-zinc-400 mt-0.5">
                        {stg.desc}
                      </p>
                    </div>
                  </div>

                  {/* Right Status Indicator */}
                  <div>
                    {isStageDone && <Check className="w-4 h-4 text-emerald-400 stroke-[2]" />}
                    {isStageActive && <Loader2 className="w-4 h-4 text-blue-400 animate-spin" />}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right Column: Activity Stream matching Image 5 */}
        <div className="lg:col-span-4 rounded-xl surface-panel p-5 border border-white/[0.08] space-y-4">
          <h3 className="text-xs font-bold text-zinc-200 uppercase font-mono tracking-wider m-0">
            Activity
          </h3>

          <div className="space-y-2.5 pt-1">
            {activityEvents.map((act, index) => (
              <div
                key={index}
                className="p-3 rounded-lg bg-zinc-900/60 border border-zinc-800/80 flex items-center justify-between text-xs"
              >
                <div className="flex items-center space-x-2.5">
                  <div className="w-7 h-7 rounded bg-zinc-800 border border-zinc-700/60 flex items-center justify-center text-zinc-400 shrink-0">
                    <Cpu className="w-3.5 h-3.5 text-blue-400" />
                  </div>
                  <div>
                    <div className="font-medium text-zinc-200">
                      {act.role}
                    </div>
                    <div className="text-[11px] text-zinc-500 line-clamp-1">
                      {act.desc}
                    </div>
                  </div>
                </div>

                <div className="flex items-center space-x-1.5 text-[10px] font-mono text-zinc-500 shrink-0">
                  <span>{act.status}</span>
                  <span className={`w-1.5 h-1.5 rounded-full ${act.status === 'Done' || act.status === 'Ready' || act.status === 'Exported' ? 'bg-emerald-400' : 'bg-zinc-600'}`} />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* 3. Bottom Output Monospace Terminal matching Image 5 */}
      <div className="space-y-2">
        <TerminalLogs projectId={id} initialLogs={initialLogs} />
      </div>
    </div>
  );
}
