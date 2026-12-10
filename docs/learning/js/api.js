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

function loginRedirect() {
  const returnTo = encodeURIComponent(window.location.pathname + window.location.search);
  const loginPage = window.location.pathname.includes("/learning/")
    ? "login.html"
    : "/learning/login.html";
  window.location.href = `${loginPage}?return_to=${returnTo}`;
}

export async function request(base, path, { method = "GET", body, signal, retries = 2, timeoutMs = 30000 } = {}) {
  const headers = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  let lastError;
  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), timeoutMs);
      let response;
      try {
        response = await fetch(`${base}${path}`, {
          method,
          headers,
          credentials: "omit",
          cache: "no-store",
          body: body === undefined ? undefined : JSON.stringify(body),
          signal: signal || controller.signal,
        });
      } finally {
        clearTimeout(timer);
      }

      if (response.status === 204) return null;
      const data = await response.json().catch(() => null);

      if (!response.ok) {
        if (response.status === 401 && token) {
          clearSession();
          loginRedirect();
          throw new ApiError(401, { code: "SESSION_EXPIRED", message: "Сессия истекла. Войдите снова." });
        }
        throw new ApiError(response.status, data?.detail || data);
      }
      return data;
    } catch (error) {
      lastError = error;
      if (error?.name === "AbortError") {
        throw new ApiError(0, { code: "API_TIMEOUT", message: `Сервер не ответил за ${Math.ceil(timeoutMs / 1000)} секунд.` });
      }
      if (error instanceof ApiError) throw error;
      if (attempt < retries) {
        await new Promise(resolve => setTimeout(resolve, 500 * Math.pow(2, attempt)));
      }
    }
  }
  throw lastError || new ApiError(0, { code: "NETWORK", message: "Нет связи с сервером. Проверь интернет." });
}


export async function apiUpload(path, formData) {
  const token = getToken();
  const headers = token ? { Authorization: `Bearer ${token}` } : {};
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method: "POST",
      headers,
      credentials: "omit",
      cache: "no-store",
      body: formData,
    });
  } catch {
    throw new ApiError(0, { code: "NETWORK", message: "Нет связи с сервером." });
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && token) {
      clearSession();
      loginRedirect();
    }
    throw new ApiError(response.status, data?.detail || data);
  }
  return data;
}

export function apiLearning(path, options) {
  return request(API_BASE, path, { timeoutMs: 30000, ...options });
}

export function apiAuth(path, options) {
  return request(AUTH_BASE, path, { timeoutMs: 45000, ...options });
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
