import { API_ORIGIN, API_BASE, AUTH_BASE, TOKEN_KEY, USER_KEY } from "./config.js";

export class ApiError extends Error {
  constructor(status, detail) {
    super(detail?.message || `HTTP ${status}`);
    this.status = status;
    this.code = detail?.code || "UNKNOWN";
    this.detail = detail;
  }
}

export function getToken() {
  return sessionStorage.getItem(TOKEN_KEY);
}

export function getUser() {
  try {
    return JSON.parse(sessionStorage.getItem(USER_KEY) || "null");
  } catch {
    return null;
  }
}

export function setSession(payload) {
  sessionStorage.setItem(TOKEN_KEY, payload.access_token);
  sessionStorage.setItem(USER_KEY, JSON.stringify(payload.user));
}

export function clearSession() {
  sessionStorage.removeItem(TOKEN_KEY);
  sessionStorage.removeItem(USER_KEY);
}

export async function request(base, path, { method = "GET", body, signal } = {}) {
  const headers = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(`${base}${path}`, {
      method,
      headers,
      credentials: "omit",
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    });
  } catch (error) {
    throw new ApiError(0, { code: "NETWORK", message: "Нет связи с сервером. Проверь интернет." });
  }

  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && token) clearSession();
    throw new ApiError(response.status, data?.detail || data);
  }
  return data;
}

export function apiLearning(path, options) {
  return request(API_BASE, path, options);
}

export function apiAuth(path, options) {
  return request(AUTH_BASE, path, options);
}

export async function logout() {
  try {
    await apiAuth("/logout", { method: "POST" });
  } catch {
    // logout should be best-effort
  }
  clearSession();
}

export { API_ORIGIN };
