/**
 * FILE: src/services/accountService.js
 *
 * PURPOSE:
 *   API calls for the signed-in user's own data (/api/v1/me): dashboard,
 *   profile + avatar, notifications and notification preferences.
 *
 * CONNECTIONS:
 *   pages/student/{Dashboard,MyProfile,Settings,Notifications}.jsx and
 *   components/layout/NotificationBell.jsx. Reference: docs/API_DOCUMENTATION.md ("Me").
 */
import apiClient from "./apiClient";

const data = (response) => response.data.data;

/** Minutes east of UTC for this browser (India = 330); the server counts streak days in local time. */
export const utcOffsetMinutes = () => -new Date().getTimezoneOffset();

export const account = {
  dashboard: () =>
    apiClient.get("/me/dashboard", { params: { utc_offset_minutes: utcOffsetMinutes() } }).then((r) => data(r).dashboard),
  profile: () => apiClient.get("/me/profile").then((r) => data(r).profile),
  updateProfile: (changes) => apiClient.patch("/me/profile", changes).then((r) => data(r).profile),
  uploadAvatar: (file) => {
    const form = new FormData();
    form.append("avatar", file);
    // Explicit multipart type: the client's JSON default would otherwise serialise the FormData as JSON.
    return apiClient
      .put("/me/profile/avatar", form, { headers: { "Content-Type": "multipart/form-data" } })
      .then((r) => data(r).profile);
  },
  removeAvatar: () => apiClient.delete("/me/profile/avatar").then((r) => data(r).profile),
};

export const notifications = {
  list: (params) => apiClient.get("/me/notifications", { params }).then(data),
  unreadCount: () => apiClient.get("/me/notifications/unread-count").then((r) => data(r).unread_count),
  markRead: (id, read = true) => apiClient.post(`/me/notifications/${id}/read`, { read }).then((r) => data(r).notification),
  markAllRead: () => apiClient.post("/me/notifications/read-all").then(data),
  remove: (id) => apiClient.delete(`/me/notifications/${id}`),
  preferences: () => apiClient.get("/me/notification-preferences").then((r) => data(r).preferences),
  savePreferences: (preferences) =>
    apiClient.put("/me/notification-preferences", { preferences }).then((r) => data(r).preferences),
};

/** "5 min ago", "yesterday", "3 Dec" — short relative times for lists. */
export function timeAgo(isoString, now = Date.now()) {
  if (!isoString) return "";
  const then = new Date(isoString).getTime();
  const seconds = Math.round((now - then) / 1000);
  if (seconds < 60) return "just now";
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} h ago`;
  const days = Math.round(hours / 24);
  if (days === 1) return "yesterday";
  if (days < 7) return `${days} days ago`;
  return new Date(isoString).toLocaleDateString(undefined, { day: "numeric", month: "short" });
}
