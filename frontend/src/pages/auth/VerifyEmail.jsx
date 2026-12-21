/**
 * FILE: src/pages/auth/VerifyEmail.jsx
 *
 * PURPOSE:
 *   Landing page for the e-mail verification link
 *   (/verify-email#token=...). Reads the token from the URL fragment and
 *   calls POST /auth/verify-email once.
 *
 * WHY useRef GUARD:
 *   React 18 StrictMode runs effects twice in development; tokens are single
 *   use, so the second call would wrongly report "expired".
 */
import { useEffect, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";

import { AuthShell } from "./AuthShell";
import { Alert, Spinner } from "../../components/ui";
import { authService } from "../../services/authService";
import { readHashToken } from "../../utils/formErrors";

export function VerifyEmail() {
  const location = useLocation();
  const started = useRef(false);
  const [state, setState] = useState({ status: "loading", message: "" });

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    const token = readHashToken(location.hash);
    if (!token) {
      setState({ status: "error", message: "This verification link is incomplete." });
      return;
    }
    authService
      .verifyEmail(token)
      .then((message) => setState({ status: "success", message }))
      .catch((err) => setState({ status: "error", message: err.message }));
  }, [location.hash]);

  return (
    <AuthShell title="E-mail verification" footer={<Link to="/login">Go to login</Link>}>
      {state.status === "loading" && <Spinner label="Verifying your e-mail…" />}
      {state.status === "success" && <Alert variant="success" title="Verified">{state.message}</Alert>}
      {state.status === "error" && (
        <Alert variant="error" title="Verification failed">
          {state.message} You can request a new link from the login page.
        </Alert>
      )}
    </AuthShell>
  );
}
