/**
 * FILE: src/components/ui/Spinner.jsx
 *
 * PURPOSE:
 *   Accessible loading indicator (role="status" + visually hidden label).
 *   `fullPage` centres it in the viewport for route-level loading.
 */
import { Loader2 } from "lucide-react";
import "./Spinner.css";

export function Spinner({ label = "Loading…", size = 22, fullPage = false }) {
  return (
    <div className={`ca-spinner${fullPage ? " ca-spinner--page" : ""}`} role="status">
      <Loader2 size={size} className="ca-spinner__icon" aria-hidden="true" />
      <span className="ca-sr-only">{label}</span>
    </div>
  );
}
