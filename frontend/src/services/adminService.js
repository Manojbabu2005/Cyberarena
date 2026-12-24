/**
 * FILE: src/services/adminService.js
 *
 * PURPOSE:
 *   Calls the admin-only /api/v1/admin endpoints. The backend enforces the
 *   admin role; hiding the page from non-admins is only a convenience.
 */
import apiClient from "./apiClient";

const unwrap = (response) => response.data.data;

export const adminService = {
  listUsers: (params) => apiClient.get("/admin/users", { params }).then(unwrap),
  getUser: (id) => apiClient.get(`/admin/users/${id}`).then(unwrap),
  setRoles: (id, roles) => apiClient.put(`/admin/users/${id}/roles`, { roles }).then((r) => unwrap(r).user),
  setActive: (id, isActive) => apiClient.patch(`/admin/users/${id}/status`, { is_active: isActive }).then((r) => unwrap(r).user),
  listMessages: (params) => apiClient.get("/admin/contact-messages", { params }).then(unwrap),
  setMessageStatus: (id, status) => apiClient.patch(`/admin/contact-messages/${id}`, { status }).then((r) => unwrap(r).message),
  deleteMessage: (id) => apiClient.delete(`/admin/contact-messages/${id}`),
  listAuditLogs: (params) => apiClient.get("/admin/audit-logs", { params }).then(unwrap),
};
