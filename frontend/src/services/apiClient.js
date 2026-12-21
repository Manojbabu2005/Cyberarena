/**
 * FILE: src/services/apiClient.js
 *
 * PURPOSE:
 *   The single Axios instance every service uses to call the Flask API.
 *
 * WHAT IT DOES AUTOMATICALLY:
 *   1. Adds "Authorization: Bearer <access token>" (token held in memory only).
 *   2. Adds "X-CSRF-Token" (copied from the ca_csrf cookie) to unsafe requests,
 *      which /auth/refresh and /auth/logout require.
 *   3. Sends cookies (withCredentials) so the HttpOnly refresh cookie reaches
 *      /api/v1/auth/*.
 *   4. When a request fails with 401 because the access token expired or was
 *      revoked, it calls /auth/refresh ONCE (shared by all concurrent requests
 *      — "single-flight"), then retries the original request with the new token.
 *   5. Converts every error into { status, code, message, details }.
 *
 * WHY THE ACCESS TOKEN IS NOT IN localStorage:
 *   Any XSS bug could read localStorage. A JS variable disappears on reload,
 *   and the HttpOnly refresh cookie silently restores the session instead.
 *
 * CONNECTIONS:
 *   Used by services/authService.js, adminService.js, healthService.js.
 *   store/slices/authSlice.js registers onSessionRefreshed / onSessionExpired.
 *
 * MODIFY WITH CARE:
 *   Cookie/header names must match backend/app/config.py.
 */
import axios from "axios";

const CSRF_COOKIE = "ca_csrf";
const CSRF_HEADER = "X-CSRF-Token";
const RETRYABLE_AUTH_CODES = new Set(["token_expired", "token_revoked", "invalid_token"]);

let accessToken = null;
let refreshPromise = null;
const handlers = { onSessionRefreshed: null, onSessionExpired: null };

export function setAccessToken(token) {
  accessToken = token || null;
}

export function getAccessToken() {
  return accessToken;
}

export function registerSessionHandlers({ onSessionRefreshed, onSessionExpired }) {
  handlers.onSessionRefreshed = onSessionRefreshed;
  handlers.onSessionExpired = onSessionExpired;
}

export function readCookie(name) {
  if (typeof document === "undefined") return null;
  const match = document.cookie.split("; ").find((row) => row.startsWith(`${name}=`));
  return match ? decodeURIComponent(match.split("=").slice(1).join("=")) : null;
}

export function normalizeError(error) {
  const body = error?.response?.data;
  return {
    status: error?.response?.status ?? null,
    code: body?.error?.code || (error?.response ? "unknown_error" : "network_error"),
    message: body?.message || error?.message || "Unable to reach CyberArena API.",
    details: body?.error?.details || null,
  };
}

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api/v1",
  timeout: 10000,
  withCredentials: true,
  headers: { "Content-Type": "application/json", Accept: "application/json" },
});

apiClient.interceptors.request.use((config) => {
  if (accessToken && !config.headers.Authorization) {
    config.headers.Authorization = `Bearer ${accessToken}`;
  }
  const method = (config.method || "get").toLowerCase();
  if (!["get", "head", "options"].includes(method)) {
    const csrf = readCookie(CSRF_COOKIE);
    if (csrf) config.headers[CSRF_HEADER] = csrf;
  }
  return config;
});

/**
 * Exchange the refresh cookie for a new access token. Concurrent callers
 * share one in-flight request. A "refresh_race" (another tab rotated the
 * cookie a moment ago) is retried once, because the browser now holds the
 * new cookie.
 */
export function refreshSession() {
  if (!refreshPromise) {
    const attempt = () => apiClient.post("/auth/refresh", null, { _skipAuthRetry: true });
    refreshPromise = attempt()
      // Errors arrive already normalized by the response interceptor below.
      .catch((error) => (error?.code === "refresh_race" ? attempt() : Promise.reject(error)))
      .then((response) => {
        const data = response.data.data;
        setAccessToken(data.access_token);
        handlers.onSessionRefreshed?.(data);
        return data;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }
  return refreshPromise;
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config || {};
    const code = error?.response?.data?.error?.code;
    const shouldRefresh =
      error?.response?.status === 401 &&
      RETRYABLE_AUTH_CODES.has(code) &&
      !original._skipAuthRetry &&
      !original._retried;

    if (shouldRefresh) {
      original._retried = true;
      try {
        const data = await refreshSession();
        original.headers = { ...(original.headers || {}), Authorization: `Bearer ${data.access_token}` };
        return apiClient(original);
      } catch {
        setAccessToken(null);
        handlers.onSessionExpired?.();
      }
    }
    return Promise.reject(normalizeError(error));
  }
);

export default apiClient;
