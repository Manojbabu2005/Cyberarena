/**
 * FILE: src/components/Logo.jsx
 * PURPOSE: The CyberArena mark and name. size="sm" is for the footer.
 * USED BY: components/layout/PublicLayout.jsx, components/layout/Sidebar.jsx, pages/auth/AuthShell.jsx, pages/public/CertificatePage.jsx.
 */
import { ShieldCheck } from "lucide-react";
import "./Logo.css";

export function Logo({ size = "default", onClick }) {
  return (
    <div className={`ca-logo ca-logo--${size}`} onClick={onClick}>
      <span className="ca-logo__mark" aria-hidden="true">
        <ShieldCheck size={size === "sm" ? 20 : 26} strokeWidth={2.2} />
      </span>
      <span className="ca-logo__text">
        Cyber<span className="ca-logo__accent">Arena</span>
      </span>
    </div>
  );
}