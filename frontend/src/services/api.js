const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

const TOKEN_KEY = 'visioncraft_token';

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export function resolveStorageUrl(path) {
  if (!path) return '';
  if (path.startsWith('http://') || path.startsWith('https://') || path.startsWith('data:')) {
    return path;
  }
  return `${API_BASE}${path}`;
}

export async function apiRequest(path, options = {}) {
  const token = getToken();
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (options.rawResponse) {
    if (!response.ok) {
      let detail = `Request failed (${response.status})`;
      try {
        const err = await response.json();
        detail = err.detail || detail;
      } catch {
        // ignore JSON parse error
      }
      throw new Error(detail);
    }
    return response;
  }

  const text = await response.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }

  if (!response.ok) {
    const message =
      (data && typeof data === 'object' && (data.detail || data.message)) ||
      `Request failed with status ${response.status}`;
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }

  return data;
}

export const api = {
  health: () => apiRequest('/health'),
  register: (payload) =>
    apiRequest('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  login: (payload) =>
    apiRequest('/api/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  me: () => apiRequest('/api/auth/me'),
  updatePreferences: (payload) =>
    apiRequest('/api/auth/preferences', { method: 'PUT', body: JSON.stringify(payload) }),
  providers: () => apiRequest('/api/auth/providers'),

  listProjects: (params = {}) => {
    const q = new URLSearchParams();
    if (params.search) q.set('search', params.search);
    if (params.status && params.status !== 'all') q.set('status', params.status);
    const qs = q.toString();
    return apiRequest(`/api/projects${qs ? `?${qs}` : ''}`);
  },
  createProject: (payload) =>
    apiRequest('/api/projects', { method: 'POST', body: JSON.stringify(payload) }),
  getProject: (id) => apiRequest(`/api/projects/${id}`),
  deleteProject: (id) => apiRequest(`/api/projects/${id}`, { method: 'DELETE' }),

  uploadScreenshot: (formData) =>
    apiRequest('/api/analyze/upload', { method: 'POST', body: formData }),
  captureUrl: (payload) =>
    apiRequest('/api/analyze/url', { method: 'POST', body: JSON.stringify(payload) }),

  startGeneration: (payload) =>
    apiRequest('/api/generate', { method: 'POST', body: JSON.stringify(payload) }),
  getWorkflow: (workflowId) => apiRequest(`/api/workflows/${workflowId}`),
  cancelWorkflow: (workflowId) =>
    apiRequest(`/api/workflows/${workflowId}/cancel`, { method: 'POST' }),

  getFiles: (projectId) => apiRequest(`/api/projects/${projectId}/files`),
  saveFiles: (projectId, payload) =>
    apiRequest(`/api/projects/${projectId}/files`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),

  refineProject: (projectId, payload) =>
    apiRequest(`/api/projects/${projectId}/refine`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  validateProject: (projectId, payload = {}) =>
    apiRequest(`/api/projects/${projectId}/validate`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  listVersions: (projectId) => apiRequest(`/api/projects/${projectId}/versions`),
  restoreVersion: (projectId, versionNumber) =>
    apiRequest(`/api/projects/${projectId}/versions/${versionNumber}/restore`, {
      method: 'POST',
    }),
  exportProjectZip: (projectId) =>
    apiRequest(`/api/projects/${projectId}/export`, {
      method: 'POST',
      rawResponse: true,
    }),
};
