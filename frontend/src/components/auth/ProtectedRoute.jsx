/**
 * FILE: src/components/auth/ProtectedRoute.jsx
 *
 * PURPOSE:
 *   Route guards used in App.jsx:
 *     <ProtectedRoute>                 -> must be logged in
 *     <ProtectedRoute roles={["admin"]}> -> must also hold one of these roles
 *
 * BEHAVIOUR:
 *   * While the session is being restored on page load, show a spinner
 *     (otherwise a logged-in user would be bounced to /login for a moment).
 *   * Anonymous users go to /login, remembering where they wanted to go.
 *   * Logged-in users without the role see a 403 message.
 *
 * SECURITY NOTE:
 *   This only controls what the browser *shows*. The Flask API checks
 *   roles on every request; bypassing this guard yields 401/403 data errors.
 */
import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useSelector } from "react-redux";
import { ShieldAlert } from "lucide-react";

import { Spinner } from "../ui";
import { selectAuthStatus, selectUser } from "../../store/slices/authSlice";

export function ProtectedRoute({ roles, children }) {
  const status = useSelector(selectAuthStatus);
  const user = useSelector(selectUser);
  const location = useLocation();

  if (status === "idle" || status === "restoring") {
    return <Spinner fullPage label="Restoring your session…" />;
  }
  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }
  if (roles && !roles.some((role) => user.roles?.includes(role))) {
    return (
      <div className="ca-forbidden" role="alert">
        <ShieldAlert size={36} aria-hidden="true" />
        <h1>Access denied</h1>
        <p>Your account does not have permission to view this page.</p>
      </div>
    );
  }
  return children ?? <Outlet />;
}
