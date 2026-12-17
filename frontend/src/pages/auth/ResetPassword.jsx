import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { AuthShell } from "./AuthShell";
import { Alert } from "../../components/ui";
import { Button, FormField, Input } from "../../components/ui";

export function ResetPassword() {
  const navigate = useNavigate();
  const [done, setDone] = useState(false);
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    setDone(true);
  };

  return (
    <AuthShell
      title="Choose a new password"
      subtitle="Set a strong password for your account."
      footer={
        <>
          <Link to="/login">Back to login</Link>
        </>
      }
    >
      <div className="ca-auth__alert">
        <Alert variant="info" title="UI preview">
          Password reset is not connected to the backend yet.
        </Alert>
      </div>
      <form className="ca-auth__form" onSubmit={handleSubmit}>
        {done ? (
          <>
            <Alert variant="success" title="Password updated">
              Your password has been changed (preview only). You can now log in.
            </Alert>
            <Button type="button" fullWidth onClick={() => navigate("/login")}>
              Go to login
            </Button>
          </>
        ) : (
          <>
            <FormField label="New password" required id="reset-pass">
              <Input
                id="reset-pass"
                type="password"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                minLength={8}
                required
              />
            </FormField>
            <FormField label="Confirm password" required id="reset-confirm">
              <Input
                id="reset-confirm"
                type="password"
                placeholder="••••••••"
                value={confirm}
                onChange={(e) => setConfirm(e.target.value)}
                required
              />
            </FormField>
            <Button type="submit" fullWidth disabled={password !== confirm || password.length < 8}>
              Reset password
            </Button>
          </>
        )}
      </form>
    </AuthShell>
  );
}