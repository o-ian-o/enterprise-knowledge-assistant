import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
});

// Request interceptor to add token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor for refresh token (simplified for prototype)
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response && error.response.status === 401) {
      // In a real app, you'd try to use the refresh token here
      // For now, just clear token and let AuthContext redirect
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
    }
    return Promise.reject(error);
  }
);

export const auth = {
  login: (email, password) => api.post('/auth/login/', { email, password }),
  register: (email, username, password) => api.post('/auth/register/', { email, username, password }),
  getProfile: () => api.get('/auth/profile/'),
};

export const documents = {
  upload: (data) => api.post('/documents/upload/', data, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }),
  getAll: () => api.get('/documents/'),
  getChunks: (id) => api.get(`/documents/${id}/chunks/`),
  delete: (id) => api.delete(`/documents/${id}/`),
};

export const chat = {
  getSessions: () => api.get('/chat/sessions/'),
  createSession: (data) => api.post('/chat/sessions/', data),
  getSession: (id) => api.get(`/chat/sessions/${id}/`),
  sendMessage: (sessionId, data) => api.post(`/chat/sessions/${sessionId}/message/`, data),
};

export const evaluation = {
  getRuns: () => api.get('/evaluation/'),
  getStats: () => api.get('/evaluation/stats/'),
  runComparison: (data) => api.post('/evaluation/compare/', data),
};

export default api;
