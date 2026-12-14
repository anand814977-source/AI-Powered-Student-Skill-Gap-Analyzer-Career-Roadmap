import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("skillgap_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status;
    if (status === 401 && localStorage.getItem("skillgap_token")) {
      const path = window.location.pathname;
      if (!path.includes("/login") && !path.includes("/register")) {
        localStorage.removeItem("skillgap_token");
        localStorage.removeItem("skillgap_user");
      }
    }
    return Promise.reject(error);
  }
);

export function extractErrorMessage(error, fallback = "Something went wrong. Please try again.") {
  const data = error?.response?.data;
  if (data?.detail) {
    if (typeof data.detail === "string") return data.detail;
  }
  if (Array.isArray(data?.errors) && data.errors.length > 0) {
    return data.errors.map((e) => `${e.field}: ${e.message}`).join("; ");
  }
  return error?.message || fallback;
}

export const authAPI = {
  register: (payload) => api.post("/api/auth/register", payload),
  login: (payload) => api.post("/api/auth/login", payload),
  logout: () => api.post("/api/auth/logout"),
  me: () => api.get("/api/auth/me"),
};

export const studentAPI = {
  getProfile: () => api.get("/api/student/profile"),
  updateProfile: (payload) => api.put("/api/student/profile", payload),
  getDashboard: () => api.get("/api/student/dashboard"),
};

export const assessmentAPI = {
  listQuestions: (params) => api.get("/api/assessments", { params }),
  submit: (payload) => api.post("/api/assessments/submit", payload),
  history: () => api.get("/api/assessments/history"),
  getById: (id) => api.get(`/api/assessments/${id}`),
};

export const skillGapAPI = {
  analyze: (payload) => api.post("/api/skill-gap/analyze", payload),
  getReports: () => api.get("/api/skill-gap/report"),
};

export const careerAPI = {
  list: () => api.get("/api/careers"),
  getById: (id) => api.get(`/api/careers/${id}`),
  recommend: (payload = { include_ai_explanation: true }) => api.post("/api/careers/recommend", payload),
  selectGoal: (careerId) => api.post("/api/careers/select-goal", { career_id: careerId }),
};

export const roadmapAPI = {
  generate: (payload) => api.post("/api/roadmap/generate", payload),
  list: () => api.get("/api/roadmap"),
  getById: (id) => api.get(`/api/roadmap/${id}`),
  updateProgress: (payload) => api.put("/api/roadmap/progress", payload),
};

export const resourceAPI = {
  list: (params) => api.get("/api/resources", { params }),
  getById: (id) => api.get(`/api/resources/${id}`),
};

export const aiAPI = {
  status: () => api.get("/api/ai/status"),
  skillAnalysis: (payload) => api.post("/api/ai/skill-analysis", payload),
  careerExplanation: (payload) => api.post("/api/ai/career-explanation", payload),
  roadmapGeneration: (payload) => api.post("/api/ai/roadmap-generation", payload),
};

export const integrationsAPI = {
  status: () => api.get("/api/integrations/status"),
  triggerN8n: (payload) => api.post("/api/integrations/n8n/trigger", payload),
  runOpenClaw: (payload) => api.post("/api/integrations/openclaw/run", payload),
};

export const adminAPI = {
  dashboard: () => api.get("/api/admin/dashboard"),
  students: (params) => api.get("/api/admin/students", { params }),
  toggleStudentStatus: (id, isActive) =>
    api.patch(`/api/admin/students/${id}/status`, null, { params: { is_active: isActive } }),
  assessments: (params) => api.get("/api/admin/assessments", { params }),
  createCareer: (payload) => api.post("/api/admin/careers", payload),
  updateCareer: (id, payload) => api.put(`/api/admin/careers/${id}`, payload),
  deleteCareer: (id) => api.delete(`/api/admin/careers/${id}`),
  listSkills: () => api.get("/api/admin/skills"),
  createSkill: (payload) => api.post("/api/admin/skills", payload),
  deleteSkill: (id) => api.delete(`/api/admin/skills/${id}`),
  createResource: (payload) => api.post("/api/admin/resources", payload),
  updateResource: (id, payload) => api.put(`/api/admin/resources/${id}`, payload),
  deleteResource: (id) => api.delete(`/api/admin/resources/${id}`),
};

export default api;
