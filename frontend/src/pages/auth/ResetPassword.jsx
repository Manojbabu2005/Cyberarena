/**
 * FILE: src/pages/auth/ResetPassword.jsx
 *
 * PURPOSE:
 *   Sets a new password using the single-use token from the e-mail link
 *   (/reset-password#token=...). On success every existing session of the
 *   account is revoked by the backend, so the user logs in again.
 */
import { useState } from "react";
import { Link, useLocation } from "react-router-dom";

import { AuthShell } from "./AuthShell";
import { Alert, Button, FormField, Input } from "../../components/ui";
import { authService } from "../../services/authService";
import { fieldErrorsFromApi, passwordProblems, readHashToken } from "../../utils/formErrors";

export function ResetPassword() {
  const location = useLocation();
  const token = readHashToken(location.hash);
  const [form, setForm] = useState({ password: "", confirm_password: "" });
  const [errors, setErrors] = useState({});
  const [apiError, setApiError] = useState("");
  const [done, setDone] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const next = {};
    const pw = passwordProblems(form.password);
    if (pw) next.password = pw;
    if (form.password !== form.confirm_password) next.confirm_password = "Passwords do not match.";
    setErrors(next);
    setApiError("");
    if (Object.keys(next).length) return;
    setSubmitting(true);
    try {
      setDone(await authService.resetPassword({ token, ...form }));
    } catch (err) {
      const fieldErrors = fieldErrorsFromApi(err);
      setErrors(fieldErrors);
      if (!Object.keys(fieldErrors).length) setApiError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell title="Choose a new password" footer={<Link to="/login">Back to login</Link>}>
      {!token && <Alert variant="error">This reset link is incomplete. Request a new one.</Alert>}
      {done && <Alert variant="success" title="Password updated">{done}</Alert>}
      {token && !done && (
        <form className="ca-auth__form" onSubmit={handleSubmit} noValidate>
          {apiError && <Alert variant="error">{apiError}</Alert>}
          <FormField label="New password" required id="reset-pass" hint="At least 8 characters, with a letter and a number" error={errors.password}>
            <Input id="reset-pass" type="password" autoComplete="new-password" value={form.password}
              onChange={(e) => setForm((f) => ({ ...f, password: e.target.value }))} hasError={!!errors.password} required />
          </FormField>
          <FormField label="Confirm password" required id="reset-confirm" error={errors.confirm_password}>
            <Input id="reset-confirm" type="password" autoComplete="new-password" value={form.confirm_password}
              onChange={(e) => setForm((f) => ({ ...f, confirm_password: e.target.value }))} hasError={!!errors.confirm_password} required />
          </FormField>
          <Button type="submit" fullWidth disabled={submitting}>
            {submitting ? "Saving…" : "Reset password"}
          </Button>
        </form>
      )}
    </AuthShell>
  );
}
