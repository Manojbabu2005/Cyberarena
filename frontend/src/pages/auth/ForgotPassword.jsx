import { useState } from "react";
import { Link } from "react-router-dom";

import { AuthShell } from "./AuthShell";
import { Alert } from "../../components/ui";
import { Button, FormField, Input } from "../../components/ui";

export function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);

  const handleSubmit = (e) => {
    e.preventDefault();
    setSent(true);
  };

  return (
    <AuthShell
      title="Reset your password"
      subtitle="Enter your email and we'll send a reset link."
      footer={
        <>
          <Link to="/login">Back to login</Link>
        </>
      }
    >
      <div className="ca-auth__alert">
        <Alert variant="info" title="UI preview">
          Email delivery is not implemented yet. This form previews the reset flow.
        </Alert>
      </div>
      <form className="ca-auth__form" onSubmit={handleSubmit}>
        {sent ? (
          <Alert variant="success" title="Check your inbox">
            If an account exists for {email}, a reset link has been sent (preview only).
          </Alert>
        ) : (
          <FormField label="Email" required id="forgot-email">
            <Input
              id="forgot-email"
              type="email"
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </FormField>
        )}
        {!sent && (
          <Button type="submit" fullWidth>
            Send reset link
          </Button>
        )}
        {sent && (
          <Link to="/reset-password">
            <Button fullWidth>Continue to reset</Button>
          </Link>
        )}
      </form>
    </AuthShell>
  );
}