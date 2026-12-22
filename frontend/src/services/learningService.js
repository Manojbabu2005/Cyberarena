/**
 * FILE: src/services/learningService.js
 *
 * PURPOSE:
 *   API calls for the learning-management system:
 *     catalog.*  public catalogue (works logged out; adds progress when logged in)
 *     learning.* the learner's own enrolments, lessons, progress and quizzes
 *
 * NOTIFICATIONS:
 *   enrol / complete / quiz submit may create notifications on the server,
 *   so they fire "ca:notifications-changed" for components/layout/NotificationBell.
 *
 * CONNECTIONS:
 *   Used by pages/public/{Courses,LearningPaths,CourseDetails,PathDetails},
 *   pages/student/{Courses,MyLearningPaths,LearningWorkspace} and
 *   components/learning/QuizPanel.jsx. Endpoint reference:
 *   docs/API_DOCUMENTATION.md ("Catalogue" and "Learning").
 */
import apiClient from "./apiClient";

const data = (response) => response.data.data;

/** These actions can create notifications: tell the header bell to refresh its count now. */
const notifyBell = (result) => {
  window.dispatchEvent(new Event("ca:notifications-changed"));
  return result;
};

export const catalog = {
  categories: () => apiClient.get("/catalog/categories").then((r) => data(r).categories),
  courses: (params) => apiClient.get("/catalog/courses", { params }).then(data),
  course: (slug) => apiClient.get(`/catalog/courses/${encodeURIComponent(slug)}`).then((r) => data(r).course),
  paths: (params) => apiClient.get("/catalog/learning-paths", { params }).then((r) => data(r).learning_paths),
  path: (slug) => apiClient.get(`/catalog/learning-paths/${encodeURIComponent(slug)}`).then((r) => data(r).learning_path),
};

export const learning = {
  enroll: (slug) => apiClient.post(`/learning/courses/${encodeURIComponent(slug)}/enroll`).then(data).then(notifyBell),
  enrollPath: (slug) =>
    apiClient.post(`/learning/paths/${encodeURIComponent(slug)}/enroll`).then((r) => data(r).learning_path).then(notifyBell),
  enrollments: () => apiClient.get("/learning/enrollments").then((r) => data(r).courses),
  paths: () => apiClient.get("/learning/paths").then((r) => data(r).learning_paths),
  resume: () => apiClient.get("/learning/resume").then((r) => data(r).resume),
  outline: (slug) => apiClient.get(`/learning/courses/${encodeURIComponent(slug)}`).then((r) => data(r).course),
  lesson: (id) => apiClient.get(`/learning/lessons/${id}`).then((r) => data(r).lesson),
  completeLesson: (id) => apiClient.post(`/learning/lessons/${id}/complete`).then((r) => data(r).enrollment).then(notifyBell),
  quiz: (id) => apiClient.get(`/learning/quizzes/${id}`).then((r) => data(r).quiz),
  submitQuiz: (id, answers) => apiClient.post(`/learning/quizzes/${id}/attempts`, { answers }).then(data).then(notifyBell),
  attempts: (id) => apiClient.get(`/learning/quizzes/${id}/attempts`).then((r) => data(r).attempts),
};

export const DIFFICULTIES = ["beginner", "intermediate", "advanced"];

export function formatMinutes(minutes) {
  if (!minutes) return "—";
  if (minutes < 60) return `${minutes} min`;
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  return m ? `${h} h ${m} min` : `${h} h`;
}
