/**
 * FILE: src/pages/auth/Login.jsx
 *
 * PURPOSE:
 *   Real login form. Dispatches the loginUser thunk (POST /auth/login).
 *   On success the access token is held in memory, the refresh cookie is
 *   set by the server, and the user is sent to the page they wanted or to
 *   their primary dashboard.
 *
 * ERROR CASES HANDLED:
 *   invalid_credentials, account_inactive, email_not_verified (offers a
 *   "resend verification" action), validation_error, rate limiting (429),
 *   network errors.
 */
import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { useDispatch, useSelector } from "react-redux";

import { AuthShell } from "./AuthShell";
import { Alert, Button, FormField, Input } from "../../components/ui";
import { loginUser } from "../../store/slices/authSlice";
import { authService } from "../../services/authService";
import { fieldErrorsFromApi } from "../../utils/formErrors";

export function Login() {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const location = useLocation();
  const user = useSelector((state) => state.auth.user);
  const [form, setForm] = useState({ email: "", password: "", remember: false });
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (user) return <Navigate to={`/app/${user.primary_role}`} replace />;

  const update = (field) => (e) =>
    setForm((f) => ({ ...f, [field]: e.target.type === "checkbox" ? e.target.checked : e.target.value }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setNotice("");
    const result = await dispatch(loginUser(form));
    setSubmitting(false);
    if (loginUser.fulfilled.match(result)) {
      const target = location.state?.from || `/app/${result.payload.primary_role}`;
      navigate(target, { replace: true });
    } else {
      setError(result.payload || { message: "Login failed." });
    }
  };

  const resend = async () => {
    try {
      setNotice(await authService.resendVerification(form.email));
      setError(null);
    } catch (err) {
      setError(err);
    }
  };

  const fieldErrors = fieldErrorsFromApi(error);

  return (
    <AuthShell
      title="Welcome back"
      subtitle="Log in to continue your learning."
      footer={
        <>
          Don't have an account? <Link to="/register">Create one</Link>
        </>
      }
    >
      {error && !Object.keys(fieldErrors).length && (
        <div className="ca-auth__alert">
          <Alert variant="error" title="Could not log in">
            {error.message}
            {error.code === "email_not_verified" && (
              <div style={{ marginTop: 8 }}>
                <Button variant="secondary" size="sm" onClick={resend}>
                  Resend verification e-mail
                </Button>
              </div>
            )}
          </Alert>
        </div>
      )}
      {notice && (
        <div className="ca-auth__alert">
          <Alert variant="success">{notice}</Alert>
        </div>
      )}
      <form className="ca-auth__form" onSubmit={handleSubmit} noValidate>
        <FormField label="Email" required id="login-email" error={fieldErrors.email}>
          <Input id="login-email" type="email" autoComplete="email" placeholder="you@example.com"
            value={form.email} onChange={update("email")} hasError={!!fieldErrors.email} required />
        </FormField>
        <FormField label="Password" required id="login-password" error={fieldErrors.password}>
          <Input id="login-password" type="password" autoComplete="current-password" placeholder="••••••••"
            value={form.password} onChange={update("password")} hasError={!!fieldErrors.password} required />
        </FormField>
        <div className="ca-auth__row">
          <label className="ca-auth__checkbox">
            <input type="checkbox" checked={form.remember} onChange={update("remember")} /> Keep me signed in for 14 days
          </label>
          <Link to="/forgot-password" className="ca-auth__link">
            Forgot password?
          </Link>
        </div>
        <Button type="submit" fullWidth disabled={submitting || !form.email || !form.password}>
          {submitting ? "Logging in…" : "Log in"}
        </Button>
      </form>
    </AuthShell>
  );
}
