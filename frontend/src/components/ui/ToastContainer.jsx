/**
 * FILE: src/components/ui/ToastContainer.jsx
 * PURPOSE: Shows short messages from uiSlice and removes them after 4.5 seconds.
 * CONCEPT: any component can dispatch pushToast(); only this one draws it.
 * USED BY: every page, through components/ui/index.js.
 */
import { useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";
import { X } from "lucide-react";
import { dismissToast } from "../../store/slices/uiSlice";
import "./ToastContainer.css";

export function ToastContainer() {
  const toasts = useSelector((state) => state.ui.toasts);
  const dispatch = useDispatch();

  useEffect(() => {
    if (toasts.length === 0) return undefined;
    const timers = toasts.map((toast) =>
      setTimeout(() => dispatch(dismissToast(toast.id)), 4500)
    );
    return () => timers.forEach(clearTimeout);
  }, [toasts, dispatch]);

  if (toasts.length === 0) return null;

  return (
    <div className="ca-toast-stack" aria-live="polite">
      {toasts.map((toast) => (
        <div key={toast.id} className={`ca-toast ca-toast--${toast.variant}`}>
          <div>
            <div className="ca-toast__title">{toast.title}</div>
            {toast.message && <div className="ca-toast__msg">{toast.message}</div>}
          </div>
          <button
            type="button"
            className="ca-toast__close"
            aria-label="Dismiss notification"
            onClick={() => dispatch(dismissToast(toast.id))}
          >
            <X size={15} />
          </button>
        </div>
      ))}
    </div>
  );
}
