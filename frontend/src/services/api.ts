import axios from "axios";

export const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
export const WS_BASE = API_BASE.replace(/^http/, "ws");

export const api = axios.create({ baseURL: API_BASE });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem("access_token");
      localStorage.removeItem("refresh_token");
      if (window.location.pathname !== "/login") {
        window.location.href = "/login";
      }
    }
    return Promise.reject(err);
  }
);

// ---- Auth ----
export const login = (email: string, password: string) =>
  api.post("/api/auth/login", { email, password });

export const register = (email: string, password: string, full_name?: string) =>
  api.post("/api/auth/register", { email, password, full_name });

export const getMe = () => api.get("/api/auth/me");

// ---- Projects ----
export const listProjects = () => api.get("/api/projects");
export const getProject = (id: string) => api.get(`/api/projects/${id}`);
export const createProject = (payload: Record<string, unknown>) => api.post("/api/projects", payload);
export const deleteProject = (id: string) => api.delete(`/api/projects/${id}`);

// ---- Workflow ----
export const analyzeProject = (id: string) => api.post(`/api/projects/${id}/analyze`);
export const approveStage = (id: string, stage: string, decision: string, comments?: string) =>
  api.post(`/api/projects/${id}/approve`, { stage, decision, comments });
export const generateProject = (id: string) => api.post(`/api/projects/${id}/generate`);
export const reviewProject = (id: string) => api.post(`/api/projects/${id}/review`);
export const fixProject = (id: string) => api.post(`/api/projects/${id}/fix`);
export const testProject = (id: string) => api.post(`/api/projects/${id}/test`);
export const executeProject = (id: string) => api.post(`/api/projects/${id}/execute`);

export const getAgentRuns = (id: string) => api.get(`/api/projects/${id}/agent-runs`);
export const getFiles = (id: string) => api.get(`/api/projects/${id}/files`);
export const getFile = (id: string, fileId: string) => api.get(`/api/projects/${id}/files/${fileId}`);
export const updateFile = (id: string, fileId: string, content: string) =>
  api.put(`/api/projects/${id}/files/${fileId}`, { content });
export const getReviews = (id: string) => api.get(`/api/projects/${id}/reviews`);
export const getTests = (id: string) => api.get(`/api/projects/${id}/tests`);
export const getReport = (id: string) => api.get(`/api/projects/${id}/reports`);
