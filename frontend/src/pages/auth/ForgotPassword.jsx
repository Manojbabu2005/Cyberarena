/**
 * FILE: src/pages/auth/ForgotPassword.jsx
 *
 * PURPOSE:
 *   Requests a password-reset e-mail (POST /auth/forgot-password). The
 *   reply is identical whether or not the account exists, so this page
 *   cannot be used to discover registered e-mails.
 */
import { useState } from "react";
import { Link } from "react-router-dom";

import { AuthShell } from "./AuthShell";
import { Alert, Button, FormField, Input } from "../../components/ui";
import { authService } from "../../services/authService";

export function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      setMessage(await authService.forgotPassword(email));
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell
      title="Reset your password"
      subtitle="Enter your account e-mail and we'll send a reset link."
      footer={<Link to="/login">Back to login</Link>}
    >
      {message ? (
        <>
          <Alert variant="success" title="Check your inbox">{message}</Alert>
          <p className="ca-auth__note">Local development: the reset link is printed in the backend terminal.</p>
        </>
      ) : (
        <form className="ca-auth__form" onSubmit={handleSubmit}>
          {error && <Alert variant="error">{error}</Alert>}
          <FormField label="Email" required id="forgot-email">
            <Input id="forgot-email" type="email" autoComplete="email" placeholder="you@example.com"
              value={email} onChange={(e) => setEmail(e.target.value)} required />
          </FormField>
          <Button type="submit" fullWidth disabled={submitting || !email}>
            {submitting ? "Sending…" : "Send reset link"}
          </Button>
        </form>
      )}
    </AuthShell>
  );
}
