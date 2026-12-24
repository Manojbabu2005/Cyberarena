/**
 * FILE: src/services/contactService.js
 * PURPOSE: Sends the public contact form (POST /contact, no login). The admin
 * inbox calls are in adminService.js.
 * USED BY: pages/public/Contact.jsx. The subject keys must match
 * ContactSubject in backend/app/models/contact.py.
 */
import apiClient from "./apiClient";

export const CONTACT_SUBJECTS = [
  ["general", "General question"],
  ["account", "Account support"],
  ["content", "Course, lab or challenge"],
  ["bug", "Bug report"],
];

export const sendContactMessage = (form) => apiClient.post("/contact", form);
