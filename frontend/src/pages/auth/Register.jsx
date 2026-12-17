import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useDispatch } from "react-redux";

import { AuthShell } from "./AuthShell";
import { Alert } from "../../components/ui";
import { Button, FormField, Input } from "../../components/ui";
import { previewLoginAs } from "../../store/slices/authSlice";

export function Register() {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const [form, setForm] = useState({ full_name: "", username: "", email: "", password: "" });

  const update = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }));

  const handleSubmit = (e) => {
    e.preventDefault();
    // Public registration creates a STUDENT account. Preview only for now.
    dispatch(previewLoginAs("student"));
    navigate("/app/student");
  };

  return (
    <AuthShell
      title="Create your account"
      subtitle="Start as a Student — roles are assigned by an administrator."
      footer={
        <>
          Already have an account? <Link to="/login">Log in</Link>
        </>
      }
    >
      <div className="ca-auth__alert">
        <Alert variant="info" title="UI preview">
          Registration is not connected to the backend yet. Submitting opens a preview student session.
        </Alert>
      </div>
      <form className="ca-auth__form" onSubmit={handleSubmit}>
        <FormField label="Full name" required id="reg-name">
          <Input id="reg-name" placeholder="Jane Doe" value={form.full_name} onChange={update("full_name")} required />
        </FormField>
        <FormField label="Username" required id="reg-username">
          <Input id="reg-username" placeholder="janedoe" value={form.username} onChange={update("username")} required />
        </FormField>
        <FormField label="Email" required id="reg-email">
          <Input id="reg-email" type="email" placeholder="you@example.com" value={form.email} onChange={update("email")} required />
        </FormField>
        <FormField label="Password" required id="reg-password" hint="Min 8 characters">
          <Input id="reg-password" type="password" placeholder="••••••••" value={form.password} onChange={update("password")} minLength={8} required />
        </FormField>
        <Button type="submit" fullWidth>
          Create account
        </Button>
      </form>
    </AuthShell>
  );
}