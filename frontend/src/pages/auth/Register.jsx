/**
 * FILE: src/pages/auth/Register.jsx
 *
 * PURPOSE:
 *   Public registration (POST /auth/register). Always creates a Student
 *   account — no role field is sent, and the backend rejects one if added.
 *   After success, shows "check your e-mail" instead of logging in, because
 *   the address must be verified first.
 */
import { useState } from "react";
import { Link } from "react-router-dom";

import { AuthShell } from "./AuthShell";
import { Alert, Button, FormField, Input } from "../../components/ui";
import { authService } from "../../services/authService";
import { fieldErrorsFromApi, passwordProblems } from "../../utils/formErrors";

const EMPTY = { full_name: "", email: "", password: "", confirm_password: "" };

export function Register() {
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [apiError, setApiError] = useState("");
  const [done, setDone] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const update = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }));

  const validate = () => {
    const next = {};
    if (form.full_name.trim().length < 2) next.full_name = "Enter your full name.";
    if (!/^\S+@\S+\.\S+$/.test(form.email)) next.email = "Enter a valid e-mail address.";
    const pw = passwordProblems(form.password);
    if (pw) next.password = pw;
    if (form.password !== form.confirm_password) next.confirm_password = "Passwords do not match.";
    return next;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const clientErrors = validate();
    setErrors(clientErrors);
    setApiError("");
    if (Object.keys(clientErrors).length) return;
    setSubmitting(true);
    try {
      const result = await authService.register(form);
      setDone(result.message);
    } catch (err) {
      const fieldErrors = fieldErrorsFromApi(err);
      setErrors(fieldErrors);
      if (!Object.keys(fieldErrors).length) setApiError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  if (done) {
    return (
      <AuthShell title="Check your inbox" subtitle={form.email}>
        <Alert variant="success" title="Account created">
          {done}
        </Alert>
        <p className="ca-auth__note">
          Local development: e-mail is not sent yet. The verification link is printed in the backend terminal.
        </p>
        <Link to="/login">Go to login</Link>
      </AuthShell>
    );
  }

  return (
    <AuthShell
      title="Create your account"
      subtitle="Every new account starts as a Student. Instructor and Admin roles are granted by an administrator."
      footer={
        <>
          Already have an account? <Link to="/login">Log in</Link>
        </>
      }
    >
      {apiError && (
        <div className="ca-auth__alert">
          <Alert variant="error">{apiError}</Alert>
        </div>
      )}
      <form className="ca-auth__form" onSubmit={handleSubmit} noValidate>
        <FormField label="Full name" required id="reg-name" error={errors.full_name}>
          <Input id="reg-name" autoComplete="name" placeholder="Jane Doe" value={form.full_name}
            onChange={update("full_name")} hasError={!!errors.full_name} required />
        </FormField>
        <FormField label="Email" required id="reg-email" error={errors.email}>
          <Input id="reg-email" type="email" autoComplete="email" placeholder="you@example.com" value={form.email}
            onChange={update("email")} hasError={!!errors.email} required />
        </FormField>
        <FormField label="Password" required id="reg-password" hint="At least 8 characters, with a letter and a number" error={errors.password}>
          <Input id="reg-password" type="password" autoComplete="new-password" value={form.password}
            onChange={update("password")} hasError={!!errors.password} required />
        </FormField>
        <FormField label="Confirm password" required id="reg-confirm" error={errors.confirm_password}>
          <Input id="reg-confirm" type="password" autoComplete="new-password" value={form.confirm_password}
            onChange={update("confirm_password")} hasError={!!errors.confirm_password} required />
        </FormField>
        <Button type="submit" fullWidth disabled={submitting}>
          {submitting ? "Creating account…" : "Create account"}
        </Button>
      </form>
    </AuthShell>
  );
}
