import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useDispatch } from "react-redux";

import { AuthShell } from "./AuthShell";
import { Alert } from "../../components/ui";
import { Button, FormField, Input } from "../../components/ui";
import { previewLoginAs } from "../../store/slices/authSlice";

export function Login() {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    // Preview only: real JWT login arrives in Module 2 (Auth & RBAC).
    dispatch(previewLoginAs("student"));
    navigate("/app/student");
  };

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
      <div className="ca-auth__alert">
        <Alert variant="info" title="UI preview">
          Authentication is not wired up yet. Any credentials will open a preview student session.
        </Alert>
      </div>
      <form className="ca-auth__form" onSubmit={handleSubmit}>
        <FormField label="Email" required id="login-email">
          <Input
            id="login-email"
            type="email"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </FormField>
        <FormField label="Password" required id="login-password">
          <Input
            id="login-password"
            type="password"
            placeholder="••••••••"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </FormField>
        <div className="ca-auth__row">
          <label className="ca-auth__checkbox">
            <input type="checkbox" /> Remember me
          </label>
          <Link to="/forgot-password" className="ca-auth__link">
            Forgot password?
          </Link>
        </div>
        <Button type="submit" fullWidth>
          Log in
        </Button>
      </form>
    </AuthShell>
  );
}