import { useEffect } from "react";
import { X } from "lucide-react";
import "./Modal.css";

export function Modal({ open, onClose, title, children, footer }) {
  useEffect(() => {
    if (!open) return undefined;
    const onKeyDown = (event) => {
      if (event.key === "Escape") onClose?.();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="ca-modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label={title}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose?.();
      }}
    >
      <div className="ca-modal">
        <div className="ca-modal__header">
          <h2 className="ca-modal__title">{title}</h2>
          <button
            type="button"
            className="ca-modal__close"
            onClick={onClose}
            aria-label="Close modal"
          >
            <X size={18} />
          </button>
        </div>
        <div className="ca-modal__body">{children}</div>
        {footer && <div className="ca-modal__footer">{footer}</div>}
      </div>
    </div>
  );
}
