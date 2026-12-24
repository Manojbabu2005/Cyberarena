/**
 * FILE: src/components/ui/Badge.jsx
 * PURPOSE: Small label for a state or category; `dot` adds a coloured point.
 * USED BY: every page, through components/ui/index.js.
 */
import "./Badge.css";

export function Badge({ children, variant = "neutral", dot = false, className = "" }) {
  return (
    <span className={`ca-badge ca-badge--${variant} ${className}`}>
      {dot && <span className="ca-badge__dot" aria-hidden="true" />}
      {children}
    </span>
  );
}
