/**
 * FILE: src/utils/formErrors.js
 *
 * PURPOSE:
 *   Small helpers for forms:
 *     fieldErrorsFromApi(error)  backend 422 details {field: [msg]} -> {field: msg}
 *     readHashToken(hash)        "#token=abc" -> "abc" (links in e-mails)
 *     passwordProblems(pw)       mirrors the backend password policy so users
 *                                get instant feedback (backend still decides)
 */
export function fieldErrorsFromApi(error) {
  const details = error?.details;
  if (!details || typeof details !== "object") return {};
  return Object.fromEntries(
    Object.entries(details).map(([field, messages]) => [field, Array.isArray(messages) ? messages[0] : String(messages)])
  );
}

export function readHashToken(hash) {
  const params = new URLSearchParams((hash || "").replace(/^#/, ""));
  return params.get("token") || "";
}

export function passwordProblems(password) {
  if (password.length < 8) return "Use at least 8 characters.";
  if (!/[A-Za-z]/.test(password) || !/\d/.test(password)) return "Include at least one letter and one number.";
  return "";
}
