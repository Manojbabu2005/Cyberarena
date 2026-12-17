import "./Badge.css";

export function Badge({ children, variant = "neutral", dot = false, className = "" }) {
  return (
    <span className={`ca-badge ca-badge--${variant} ${className}`}>
      {dot && <span className="ca-badge__dot" aria-hidden="true" />}
      {children}
    </span>
  );
}
