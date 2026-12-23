/**
 * FILE: src/services/labService.js
 *
 * PURPOSE:
 *   API calls for virtual labs (Phase 6):
 *     labs.*        student side: catalogue, sessions, answers, network, results
 *     manageLabs.*  instructor/admin lab management and running sessions
 *     terminalUrl() address of the terminal WebSocket (no secrets in it)
 *
 * SECURITY NOTE:
 *   The browser never learns answers, container ids or other users' sessions.
 *   Opening a terminal needs a one-time ticket, sent as the first WebSocket
 *   message (components/labs/LabTerminal.jsx).
 *
 * CONNECTIONS:
 *   pages/student/{PracticeLabs,LabDetails,LabWorkspace,NetworkView,LabResults},
 *   pages/shared/LabManagement. Endpoints: docs/API_DOCUMENTATION.md ("Virtual labs").
 */
import apiClient from "./apiClient";

const data = (response) => response.data.data;
const enc = encodeURIComponent;
const session = (response) => data(response).session;
const lab = (response) => data(response).lab;

// Starting containers takes longer than an ordinary request.
const SLOW = { timeout: 90000 };

const notifyBell = (result) => {
  window.dispatchEvent(new Event("ca:notifications-changed"));
  return result;
};

export const labs = {
  list: (params) => apiClient.get("/labs/catalog", { params }).then(data),
  get: (slug) => apiClient.get(`/labs/catalog/${enc(slug)}`).then(lab),
  start: (slug) => apiClient.post(`/labs/catalog/${enc(slug)}/start`, {}, SLOW).then(session),
  sessions: (slug) => apiClient.get("/labs/sessions", { params: slug ? { lab: slug } : {} }).then((r) => data(r).sessions),
  session: (id) => apiClient.get(`/labs/sessions/${enc(id)}`).then(session),
  stop: (id) => apiClient.post(`/labs/sessions/${enc(id)}/stop`, {}, SLOW).then(session).then(notifyBell),
  reset: (id) => apiClient.post(`/labs/sessions/${enc(id)}/reset`, {}, SLOW).then(session),
  network: (id) => apiClient.get(`/labs/sessions/${enc(id)}/network`).then((r) => data(r).network),
  answer: (id, taskId, answer) =>
    apiClient.post(`/labs/sessions/${enc(id)}/tasks/${taskId}/answer`, { answer }).then((r) => data(r).result),
  hint: (id, taskId) => apiClient.post(`/labs/sessions/${enc(id)}/tasks/${taskId}/hint`, {}).then((r) => data(r).hint),
  terminalTicket: (id) => apiClient.post(`/labs/sessions/${enc(id)}/terminal-ticket`, {}).then((r) => data(r).ticket),
};

export const manageLabs = {
  options: () => apiClient.get("/manage/labs/options").then(data),
  list: (params) => apiClient.get("/manage/labs", { params }).then((r) => data(r).labs),
  get: (id) => apiClient.get(`/manage/labs/${id}`).then(lab),
  create: (body) => apiClient.post("/manage/labs", body).then(lab),
  update: (id, body) => apiClient.patch(`/manage/labs/${id}`, body).then(lab),
  archive: (id) => apiClient.delete(`/manage/labs/${id}`),
  submit: (id, note = "") => apiClient.post(`/manage/labs/${id}/submit`, { note }).then(lab),
  review: (id, decision, note = "") => apiClient.post(`/manage/labs/${id}/review`, { decision, note }).then(lab),
  unpublish: (id, note = "") => apiClient.post(`/manage/labs/${id}/unpublish`, { note }).then(lab),
  sessions: (id) => apiClient.get(`/manage/labs/${id}/sessions`).then((r) => data(r).sessions),
  active: () => apiClient.get("/manage/lab-sessions").then((r) => data(r).sessions),
  stopSession: (id) => apiClient.post(`/manage/lab-sessions/${enc(id)}/stop`, {}, SLOW).then(session),
};

export function terminalUrl() {
  const base = apiClient.defaults.baseURL.replace(/\/$/, "");
  const url = new URL(`${base}/labs/terminal`, window.location.href);
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  return url.toString();
}

export const ACTIVE_STATUSES = new Set(["provisioning", "running", "resetting", "stopping"]);

export const SESSION_LABEL = {
  provisioning: "Starting", running: "Running", resetting: "Resetting", stopping: "Stopping",
  completed: "Completed", stopped: "Stopped", expired: "Expired", failed: "Failed",
};
export const SESSION_VARIANT = {
  provisioning: "warning", running: "success", resetting: "warning", stopping: "warning",
  completed: "success", stopped: "neutral", expired: "neutral", failed: "danger",
};
export const END_REASON = {
  student_stopped: "You stopped the lab.",
  admin_stopped: "An administrator stopped the lab.",
  time_limit: "The time limit was reached.",
  idle_limit: "The lab was closed after a long time without activity.",
  start_failed: "The environment could not be started.",
  reset_failed: "The environment could not be reset.",
  machine_failed: "The lab machine stopped unexpectedly.",
};
export const MY_STATUS = {
  not_started: ["Not started", "neutral"], in_progress: ["In progress", "warning"],
  attempted: ["Attempted", "blue"], completed: ["Completed", "success"],
};
