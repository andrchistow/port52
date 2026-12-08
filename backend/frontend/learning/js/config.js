const host = window.location.hostname;
const isLocal = host === "localhost" || host === "127.0.0.1";

export const API_ORIGIN =
  window.P52_API_ORIGIN || (isLocal ? "http://127.0.0.1:8001" : "https://port52.freesrv.com");
export const API_BASE = `${API_ORIGIN}/api/learning`;
export const AUTH_BASE = `${API_ORIGIN}/api/auth`;
export const TOKEN_KEY = "p52_token";
export const USER_KEY = "p52_user";
