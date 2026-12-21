/**
 * FILE: src/services/authService.js
 *
 * PURPOSE:
 *   One function per /api/v1/auth endpoint. Each returns the envelope's
 *   `data` (or `message` for generic replies) so components never deal with
 *   Axios response objects.
 *
 * CONNECTIONS:
 *   Uses services/apiClient.js. Used by store/slices/authSlice.js and the
 *   auth / settings pages.
 */
import apiClient, { refreshSession } from "./apiClient";

const unwrap = (response) => response.data.data;
const message = (response) => response.data.message;

export const authService = {
  register: (payload) => apiClient.post("/auth/register", payload).then((r) => ({ ...unwrap(r), message: message(r) })),
  login: (payload) => apiClient.post("/auth/login", payload).then(unwrap),
  refresh: () => refreshSession(),
  logout: () => apiClient.post("/auth/logout").then(message),
  me: () => apiClient.get("/auth/me").then(unwrap),
  verifyEmail: (token) => apiClient.post("/auth/verify-email", { token }).then(message),
  resendVerification: (email) => apiClient.post("/auth/resend-verification", { email }).then(message),
  forgotPassword: (email) => apiClient.post("/auth/forgot-password", { email }).then(message),
  resetPassword: (payload) => apiClient.post("/auth/reset-password", payload).then(message),
  changePassword: (payload) => apiClient.post("/auth/change-password", payload).then(unwrap),
  listSessions: () => apiClient.get("/auth/sessions").then((r) => unwrap(r).sessions),
  revokeSession: (id) => apiClient.delete(`/auth/sessions/${encodeURIComponent(id)}`).then(message),
};
