/**
 * Axios HTTP & WebSocket API Client
 * ---------------------------------
 * Why this matters:
 * This module is the single source of truth for all network communication between
 * the React frontend and the FastAPI backend.
 * 
 * Key architectural features:
 * 1. Base URL Flexibility:
 *    - Defaults to `/api` (for local dev proxy or single-server Render deployments).
 *    - Supports `VITE_API_BASE_URL` override if the frontend is hosted on Vercel
 *      and the backend is on Render.
 * 2. Dynamic WebSocket Protocol Resolution:
 *    - Automatically picks `wss://` on HTTPS sites (production) and `ws://` on HTTP (localhost).
 *    - Accurately targets the backend host regardless of port or domain differences.
 * 3. Streamlined Endpoint Functions:
 *    - Grouped logically by entity: Projects, Images, Diagnostics, Reconstruction, 3D Models, Settings.
 */

import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

export const getHealth = () => api.get('/health');
export const getNetworkInfo = () => api.get('/network-info');

// Projects
export const getProjects = () => api.get('/projects');
export const getProjectStatsSummary = () => api.get('/projects/stats/summary');
export const getProject = (id) => api.get(`/projects/${id}`);
export const createProject = (data) => api.post('/projects', data);
export const deleteProject = (id) => api.delete(`/projects/${id}`);

// Images
export const getProjectImages = (projectId) => api.get(`/projects/${projectId}/images`);
export const uploadImages = (projectId, formData, onUploadProgress) => {
  return api.post(`/projects/${projectId}/images`, formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    onUploadProgress,
  });
};
export const deleteImage = (projectId, imageId) => api.delete(`/projects/${projectId}/images/${imageId}`);

// Analysis & Angle Coverage
export const getImageAnalysis = (projectId) => api.get(`/projects/${projectId}/analysis`);
export const getAngleCoverage = (projectId) => api.get(`/projects/${projectId}/analysis/coverage`);

// Features
export const getFeatureMatches = (projectId) => api.get(`/projects/${projectId}/features`);
export const runFeatureMatch = (projectId, data) => api.post(`/projects/${projectId}/features`, data);

// Reconstruction
export const startReconstruction = (projectId, data) => api.post(`/projects/${projectId}/reconstruct`, data);
export const cancelReconstruction = (projectId) => api.post(`/projects/${projectId}/cancel`);
export const getReconstructionStatus = (projectId) => api.get(`/projects/${projectId}/status`);
export const getReconstructionLogs = (projectId, limit = 200) => api.get(`/projects/${projectId}/logs?limit=${limit}`);
export const getCameraPoses = (projectId) => api.get(`/projects/${projectId}/camera_poses`);

// Resolve backend asset & download URLs for both unified and split Vercel+Render deployments
export const resolveAssetUrl = (path) => {
  if (!path) return '';
  if (path.startsWith('http://') || path.startsWith('https://') || path.startsWith('blob:')) {
    return path;
  }
  const customBase = import.meta.env.VITE_API_BASE_URL;
  if (customBase && customBase.startsWith('http')) {
    const origin = new URL(customBase).origin;
    return `${origin}${path.startsWith('/') ? '' : '/'}${path}`;
  }
  return path;
};

// 3D Models & Point Clouds
export const getProjectModels = (projectId) => api.get(`/projects/${projectId}/models`);
export const getModelStats = (projectId) => api.get(`/projects/${projectId}/models/stats`);
export const getModelDownloadUrl = (projectId, filename) =>
  resolveAssetUrl(`/api/projects/${projectId}/models/download/${filename}`);

// Settings & AI Engine
export const getAppSettings = () => api.get('/settings');
export const updateAppSettings = (data) => api.post('/settings', data);

// WebSocket URL
export const getProjectWsUrl = (projectId) => {
  const customBase = import.meta.env.VITE_API_BASE_URL;
  if (customBase && customBase.startsWith('http')) {
    const wsProto = customBase.startsWith('https') ? 'wss:' : 'ws:';
    const host = new URL(customBase).host;
    return `${wsProto}//${host}/ws/projects/${projectId}`;
  }
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const host = window.location.host;
  return `${protocol}//${host}/ws/projects/${projectId}`;
};

export default api;
