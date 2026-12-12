import apiClient, { clearAuthToken, setAuthToken } from "./apiClient.js";

export async function registerAccount(payload) {
  const response = await apiClient.post("/auth/register/", payload);
  if (response.data?.token) {
    setAuthToken(response.data.token);
  }
  return response.data;
}

export async function loginAccount(identifier, password) {
  const response = await apiClient.post("/auth/login/", { identifier, password });
  if (response.data?.token) {
    setAuthToken(response.data.token);
  }
  return response.data;
}

export async function logoutAccount() {
  try {
    const response = await apiClient.post("/auth/logout/");
    return response.data;
  } finally {
    clearAuthToken();
  }
}

export async function getCurrentUser() {
  const response = await apiClient.get("/auth/me/");
  return response.data;
}
