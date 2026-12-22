/**
 * FILE: src/services/ctfService.js
 *
 * PURPOSE:
 *   API calls for the CTF system (Phase 5):
 *     ctf.*        student side: challenges, hints, flag submission, history,
 *                  points ledger, leaderboard
 *     manageCtf.*  instructor/admin challenge management
 *
 * SECURITY NOTE:
 *   The frontend never receives a flag or flag hash. Flags typed by an
 *   author are sent once (create/edit) and the server only answers
 *   `has_flag`. Correctness is decided by the backend only.
 *
 * CONNECTIONS:
 *   pages/student/{CtfChallenges,ChallengeDetail,Leaderboard},
 *   pages/shared/ChallengeManagement. Endpoints: docs/API_DOCUMENTATION.md ("CTF").
 */
import apiClient from "./apiClient";

const data = (response) => response.data.data;
const enc = encodeURIComponent;

/** A solve can create a notification: refresh the header bell immediately. */
const notifyBell = (result) => {
  window.dispatchEvent(new Event("ca:notifications-changed"));
  return result;
};

export const ctf = {
  challenges: (params) => apiClient.get("/ctf/challenges", { params }).then(data),
  challenge: (slug) => apiClient.get(`/ctf/challenges/${enc(slug)}`).then((r) => data(r).challenge),
  unlockHint: (slug, hintId) =>
    apiClient.post(`/ctf/challenges/${enc(slug)}/hints/${hintId}/unlock`).then((r) => data(r).hint),
  submit: (slug, flag) =>
    apiClient.post(`/ctf/challenges/${enc(slug)}/submit`, { flag }).then((r) => data(r).result).then(notifyBell),
  submissions: (params) => apiClient.get("/ctf/submissions", { params }).then(data),
  points: () => apiClient.get("/ctf/points").then(data),
  leaderboard: (period = "all") => apiClient.get("/ctf/leaderboard", { params: { period } }).then(data),
};

export const manageCtf = {
  list: (params) => apiClient.get("/manage/challenges", { params }).then((r) => data(r).challenges),
  get: (id) => apiClient.get(`/manage/challenges/${id}`).then((r) => data(r).challenge),
  create: (body) => apiClient.post("/manage/challenges", body).then((r) => data(r).challenge),
  update: (id, body) => apiClient.patch(`/manage/challenges/${id}`, body).then((r) => data(r).challenge),
  archive: (id) => apiClient.delete(`/manage/challenges/${id}`),
  submit: (id, note = "") => apiClient.post(`/manage/challenges/${id}/submit`, { note }).then((r) => data(r).challenge),
  review: (id, decision, note = "") =>
    apiClient.post(`/manage/challenges/${id}/review`, { decision, note }).then((r) => data(r).challenge),
  unpublish: (id, note = "") => apiClient.post(`/manage/challenges/${id}/unpublish`, { note }).then((r) => data(r).challenge),
  submissions: (id) => apiClient.get(`/manage/challenges/${id}/submissions`).then((r) => data(r).submissions),
  addHint: (id, body) => apiClient.post(`/manage/challenges/${id}/hints`, body).then((r) => data(r).challenge),
  updateHint: (hintId, body) => apiClient.patch(`/manage/challenge-hints/${hintId}`, body).then((r) => data(r).challenge),
  deleteHint: (hintId) => apiClient.delete(`/manage/challenge-hints/${hintId}`).then((r) => data(r).challenge),
};

export const CTF_CATEGORIES = [
  ["linux", "Linux"],
  ["networking", "Networking"],
  ["cryptography", "Cryptography"],
  ["web-security", "Web security"],
  ["digital-forensics", "Digital forensics"],
  ["log-analysis", "Log analysis"],
  ["defensive-security", "Defensive security"],
];

export const DIFFICULTY_VARIANT = { beginner: "success", intermediate: "warning", advanced: "danger" };
