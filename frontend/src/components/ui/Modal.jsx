/**
 * FILE: src/components/ui/Modal.jsx
 *
 * PURPOSE:
 *   Dialog over the page. Closes with Escape, the X or a click outside.
 *
 * KEYBOARD:
 *   Focus moves into the dialog when it opens, Tab stays inside while it is
 *   open, and focus returns to the button that opened it afterwards.
 */
import { useEffect, useRef } from "react";
import { X } from "lucide-react";
import "./Modal.css";

const FOCUSABLE = "a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex='0']";

export function Modal({ open, onClose, title, children, footer }) {
  const dialog = useRef(null);
  const close = useRef(onClose);
  close.current = onClose;

  useEffect(() => {
    if (!open) return undefined;
    const opener = document.activeElement;
    dialog.current.focus();

    const onKeyDown = (event) => {
      if (event.key === "Escape") close.current?.();
      if (event.key !== "Tab") return;
      const items = [...dialog.current.querySelectorAll(FOCUSABLE)];
      const first = items[0];
      const last = items[items.length - 1];
      const inside = dialog.current.contains(document.activeElement) && document.activeElement !== dialog.current;
      if (event.shiftKey && (!inside || document.activeElement === first)) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && (!inside || document.activeElement === last)) {
        event.preventDefault();
        first.focus();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      if (opener?.isConnected) opener.focus?.();
    };
  }, [open]);

  if (!open) return null;

  return (
    <div
      className="ca-modal-backdrop"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose?.();
      }}
    >
      <div className="ca-modal" role="dialog" aria-modal="true" aria-label={title} tabIndex={-1} ref={dialog}>
        <div className="ca-modal__header">
          <h2 className="ca-modal__title">{title}</h2>
          <button
            type="button"
            className="ca-modal__close"
            onClick={onClose}
            aria-label="Close modal"
          >
            <X size={18} aria-hidden="true" />
          </button>
        </div>
        <div className="ca-modal__body">{children}</div>
        {footer && <div className="ca-modal__footer">{footer}</div>}
      </div>
    </div>
  );
}
