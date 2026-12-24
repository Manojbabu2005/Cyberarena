/**
 * FILE: src/components/BackendStatus.jsx
 * PURPOSE: Small pill that shows whether the API and its database answer. It asks once and
 * again when clicked; systemSlice keeps the answer.
 * UNDERSTAND FIRST: it reports the health endpoint only, not every feature.
 * USED BY: components/layout/AppHeader.jsx, components/layout/PublicLayout.jsx.
 */
import { useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";
import { AlertTriangle, CheckCircle2, Loader2, RefreshCw, XCircle } from "lucide-react";

import { checkBackendConnectivity } from "../store/slices/systemSlice";
import "./BackendStatus.css";

export function BackendStatus({ compact = false }) {
  const dispatch = useDispatch();
  const { apiReachable, status, database, environment } = useSelector(
    (state) => state.system
  );

  useEffect(() => {
    if (status === "idle") {
      dispatch(checkBackendConnectivity());
    }
  }, [dispatch, status]);

  const checking = status === "loading" || status === "idle";
  const dbConnected = Boolean(database?.connected);

  let stateClass = "down";
  let label = "Backend offline";
  if (checking) {
    stateClass = "checking";
    label = "Checking backend…";
  } else if (apiReachable && dbConnected) {
    stateClass = "ok";
    label = compact ? "API & DB online" : "API & DB connected";
  } else if (apiReachable && !dbConnected) {
    stateClass = "warn";
    label = compact ? "API online · DB offline" : "API online · DB unavailable";
  }

  const tooltip = checking
    ? "Probing Flask API (/api/v1/health)"
    : apiReachable
    ? `Flask API (${environment || "dev"}): ${database?.message || "Connected"}`
    : "Flask API unreachable. Start backend on port 5000.";

  return (
    <button
      type="button"
      className={`ca-backend-status ca-backend-status--${stateClass}`}
      onClick={() => dispatch(checkBackendConnectivity())}
      title={`${tooltip} — Click to re-check`}
      aria-label={`Backend connectivity: ${label}`}
    >
      {checking ? (
        <Loader2 size={14} className="ca-backend-status__spin" aria-hidden="true" />
      ) : stateClass === "ok" ? (
        <CheckCircle2 size={14} className="ca-backend-status__dot--ok" aria-hidden="true" />
      ) : stateClass === "warn" ? (
        <AlertTriangle size={14} className="ca-backend-status__dot--warn" aria-hidden="true" />
      ) : (
        <XCircle size={14} className="ca-backend-status__dot--down" aria-hidden="true" />
      )}
      <span className="ca-backend-status__text">{label}</span>
      {!checking && <RefreshCw size={11} className="ca-backend-status__refresh" aria-hidden="true" />}
    </button>
  );
}
