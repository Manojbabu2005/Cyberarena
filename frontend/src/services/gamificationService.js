/**
 * FILE: src/services/gamificationService.js
 *
 * PURPOSE:
 *   API calls for achievements, certificates, announcements, public profiles
 *   and the learner's own analytics (Phase 8). `manage*` need a staff role;
 *   the server checks that.
 *
 * CONNECTIONS: docs/GAMIFICATION_GUIDE.md, docs/API_DOCUMENTATION.md.
 */
import apiClient from "./apiClient";
import { utcOffsetMinutes } from "./accountService";

const data = (response) => response.data.data;
const enc = encodeURIComponent;

export const gamification = {
  achievements: () => apiClient.get("/me/achievements").then((r) => data(r).achievements),
  certificates: () => apiClient.get("/me/certificates").then((r) => data(r).certificates),
  announcements: () => apiClient.get("/me/announcements").then((r) => data(r).announcements),
  analytics: (days) => apiClient.get("/me/analytics", { params: { days, utc_offset_minutes: utcOffsetMinutes() } }).then((r) => data(r).analytics),
  learner: (id) => apiClient.get(`/learners/${enc(id)}`).then((r) => data(r).learner),
  verify: (code) => apiClient.get(`/certificates/${enc(code)}`).then((r) => data(r).certificate),
};

export const manageAchievements = {
  list: () => apiClient.get("/manage/achievements").then(data),
  create: (body) => apiClient.post("/manage/achievements", body).then((r) => data(r).achievement),
  update: (id, body) => apiClient.patch(`/manage/achievements/${id}`, body).then((r) => data(r).achievement),
  remove: (id) => apiClient.delete(`/manage/achievements/${id}`),
};

export const manageCertificates = {
  list: (params) => apiClient.get("/manage/certificates", { params }).then(data),
  revoke: (id, reason) => apiClient.post(`/manage/certificates/${id}/revoke`, { reason }).then((r) => data(r).certificate),
  restore: (id) => apiClient.post(`/manage/certificates/${id}/restore`).then((r) => data(r).certificate),
};

export const manageAnnouncements = {
  list: () => apiClient.get("/manage/announcements").then(data),
  create: (body) => apiClient.post("/manage/announcements", body).then((r) => data(r).announcement),
  update: (id, body) => apiClient.patch(`/manage/announcements/${id}`, body).then((r) => data(r).announcement),
  publish: (id) => apiClient.post(`/manage/announcements/${id}/publish`, {}, { timeout: 60000 }).then(data),
  withdraw: (id) => apiClient.post(`/manage/announcements/${id}/withdraw`).then((r) => data(r).announcement),
  remove: (id) => apiClient.delete(`/manage/announcements/${id}`),
};
