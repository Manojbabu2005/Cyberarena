/**
 * FILE: src/components/ui/Alert.jsx
 * PURPOSE: Coloured message box (info, success, warning, error). The icon and the text
 * carry the meaning, not only the colour.
 * USED BY: every page, through components/ui/index.js.
 */
import { AlertCircle, CheckCircle2, Info, AlertTriangle } from "lucide-react";
import "./Alert.css";

const ICONS = {
  info: Info,
  success: CheckCircle2,
  warning: AlertTriangle,
  error: AlertCircle,
};

export function Alert({ variant = "info", title, children, className = "" }) {
  const Icon = ICONS[variant] || Info;
  return (
    <div className={`ca-alert ca-alert--${variant} ${className}`} role="status">
      <Icon size={18} className="ca-alert__icon" aria-hidden="true" />
      <div>
        {title && <div className="ca-alert__title">{title}</div>}
        <div className="ca-alert__body">{children}</div>
      </div>
    </div>
  );
}
