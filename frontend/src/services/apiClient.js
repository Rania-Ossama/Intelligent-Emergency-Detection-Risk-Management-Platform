import axios from "axios";

const API_BASE_URL =
  import.meta.env?.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

const TOKEN_STORAGE_KEY = "emergency_platform_auth_token";

export function getAuthToken() {
  if (typeof localStorage === "undefined") {
    return "";
  }
  return localStorage.getItem(TOKEN_STORAGE_KEY) || "";
}

export function setAuthToken(token) {
  if (typeof localStorage === "undefined") {
    return;
  }
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

export function clearAuthToken() {
  if (typeof localStorage === "undefined") {
    return;
  }
  localStorage.removeItem(TOKEN_STORAGE_KEY);
}

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
});

// attach drf auth token automatically when logged in
apiClient.interceptors.request.use((config) => {
  const token = getAuthToken();
  if (token) {
    config.headers.Authorization = `Token ${token}`;
  }
  return config;
});

// normalize api errors into a consistent shape
export function extractApiError(error) {
  const payload = error?.response?.data;
  if (payload && typeof payload === "object") {
    return {
      status: error.response.status,
      message: payload.message || "Request failed",
      errors: payload.errors || null,
    };
  }
  return {
    status: error?.response?.status || 0,
    message: error?.message || "Network error",
    errors: null,
  };
}

export default apiClient;
