/**
 * FILE: src/services/manageService.js
 *
 * PURPOSE:
 *   API calls of the instructor and admin workspaces (Phase 7):
 *     manageCourses.*  course tree, order, lessons, files, quizzes, review
 *     managePaths.*    learning paths and categories (admin)
 *     analytics.*      dashboards, course analytics, learners, reports
 *
 *   The server decides who may do what; hiding a button is only a convenience.
 *
 * CONNECTIONS:
 *   pages/shared/CourseManagement and course/*, pages/instructor/*, pages/admin/*.
 *   Endpoints: docs/API_DOCUMENTATION.md ("Authoring", "Analytics").
 */
import apiClient from "./apiClient";
import { utcOffsetMinutes } from "./accountService";

const data = (response) => response.data.data;
const course = (response) => data(response).course;

export const manageCourses = {
  options: () => apiClient.get("/manage/courses/options").then(data),
  list: (params) => apiClient.get("/manage/courses", { params }).then((r) => data(r).courses),
  get: (id) => apiClient.get(`/manage/courses/${id}`).then(course),
  create: (body) => apiClient.post("/manage/courses", body).then(course),
  update: (id, body) => apiClient.patch(`/manage/courses/${id}`, body).then(course),
  archive: (id) => apiClient.delete(`/manage/courses/${id}`),
  submit: (id, note = "") => apiClient.post(`/manage/courses/${id}/submit`, { note }).then(course),
  review: (id, decision, note = "") => apiClient.post(`/manage/courses/${id}/review`, { decision, note }).then(course),
  unpublish: (id, note = "") => apiClient.post(`/manage/courses/${id}/unpublish`, { note }).then(course),
  setStructure: (id, modules) => apiClient.put(`/manage/courses/${id}/structure`, { modules }).then(course),
  addModule: (id, title) => apiClient.post(`/manage/courses/${id}/modules`, { title }).then(course),
  updateModule: (id, body) => apiClient.patch(`/manage/modules/${id}`, body).then(course),
  removeModule: (id) => apiClient.delete(`/manage/modules/${id}`),
  addLesson: (moduleId, title) => apiClient.post(`/manage/modules/${moduleId}/lessons`, { title }).then(data),
  updateLesson: (id, body) => apiClient.patch(`/manage/lessons/${id}`, body).then(course),
  removeLesson: (id) => apiClient.delete(`/manage/lessons/${id}`),
  addLink: (lessonId, body) => apiClient.post(`/manage/lessons/${lessonId}/resources`, body).then((r) => data(r).resource),
  uploadFile: (lessonId, file, title = "") => {
    const form = new FormData();
    form.append("file", file);
    form.append("title", title);
    return apiClient
      .post(`/manage/lessons/${lessonId}/files`, form, { headers: { "Content-Type": "multipart/form-data" }, timeout: 60000 })
      .then((r) => data(r).resource);
  },
  removeResource: (id) => apiClient.delete(`/manage/resources/${id}`),
  saveQuiz: (lessonId, body) => apiClient.put(`/manage/lessons/${lessonId}/quiz`, body).then((r) => data(r).quiz),
  removeQuiz: (lessonId) => apiClient.delete(`/manage/lessons/${lessonId}/quiz`),
};

const path = (response) => data(response).learning_path;

export const managePaths = {
  list: () => apiClient.get("/manage/learning-paths").then((r) => data(r).learning_paths),
  create: (body) => apiClient.post("/manage/learning-paths", body).then(path),
  update: (id, body) => apiClient.patch(`/manage/learning-paths/${id}`, body).then(path),
  setCourses: (id, courseIds) => apiClient.put(`/manage/learning-paths/${id}/courses`, { course_ids: courseIds }).then(path),
  setPublished: (id, publish) => apiClient.post(`/manage/learning-paths/${id}/status`, { publish }).then(path),
  archive: (id) => apiClient.delete(`/manage/learning-paths/${id}`),
  createCategory: (name) => apiClient.post("/manage/categories", { name }).then((r) => data(r).category),
  renameCategory: (id, name) => apiClient.patch(`/manage/categories/${id}`, { name }).then((r) => data(r).category),
  removeCategory: (id) => apiClient.delete(`/manage/categories/${id}`),
};

const period = (days) => ({ params: { days, utc_offset_minutes: utcOffsetMinutes() } });

export const analytics = {
  instructor: (days) => apiClient.get("/analytics/instructor/overview", period(days)).then((r) => data(r).overview),
  admin: (days) => apiClient.get("/analytics/admin/overview", period(days)).then((r) => data(r).overview),
  course: (id, days) => apiClient.get(`/analytics/courses/${id}`, period(days)).then((r) => data(r).analytics),
  learners: (id, params) => apiClient.get(`/analytics/courses/${id}/learners`, { params }).then(data),
  learner: (id, userId) => apiClient.get(`/analytics/courses/${id}/learners/${userId}`).then((r) => data(r).learner),
  retention: () => apiClient.get("/analytics/admin/retention").then((r) => data(r).retention),
  report: (name) => apiClient.get(`/analytics/admin/reports/${name}`).then((r) => data(r).report),
  reportCsv: (name) => apiClient.get(`/analytics/admin/reports/${name}/csv`, { responseType: "blob", timeout: 60000 }).then((r) => r.data),
};

/** Hand a file received from the API to the browser's normal download. */
export function saveBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** 1 lesson, 2 lessons */
export const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

/** null means "no data yet", which is not the same as 0 %. */
export const pct = (value) => (value === null || value === undefined ? "—" : `${value}%`);

export const LEARNER_STATUS = {
  needs_attention: ["Needs attention", "warning"], not_started: ["Not started", "neutral"],
  in_progress: ["In progress", "blue"], completed: ["Completed", "success"],
};
