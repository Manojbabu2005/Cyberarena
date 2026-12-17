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