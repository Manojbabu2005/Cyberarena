/**
 * FILE: src/components/ui/FormElements.jsx
 * PURPOSE: Label + control + hint or error. FormField links the message to the
 * control, so a screen reader reads the error together with the field.
 */
import { Children, cloneElement, isValidElement, useId } from "react";
import "./FormElements.css";

export function FormField({ id, label, required = false, hint, error, children }) {
  const messageId = useId();
  const only = Children.count(children) === 1 && isValidElement(children) ? children : null;
  const control = only && (error || hint)
    ? cloneElement(only, { "aria-describedby": messageId, "aria-invalid": error ? true : undefined })
    : children;
  return (
    <div className="ca-field">
      {label && (
        <label htmlFor={id} className="ca-field__label">
          {label}
          {required && <span className="ca-field__required" aria-hidden="true">*</span>}
        </label>
      )}
      {control}
      {error ? (
        <span id={messageId} className="ca-field__error" role="alert">
          {error}
        </span>
      ) : (
        hint && <span id={messageId} className="ca-field__hint">{hint}</span>
      )}
    </div>
  );
}

export function Input({ hasError = false, className = "", ...props }) {
  return (
    <input
      className={`ca-input ${hasError ? "ca-input--error" : ""} ${className}`}
      {...props}
    />
  );
}

export function Select({ hasError = false, className = "", children, ...props }) {
  return (
    <select
      className={`ca-select ${hasError ? "ca-select--error" : ""} ${className}`}
      {...props}
    >
      {children}
    </select>
  );
}

export function Textarea({ hasError = false, className = "", rows = 4, ...props }) {
  return (
    <textarea
      rows={rows}
      className={`ca-textarea ${hasError ? "ca-textarea--error" : ""} ${className}`}
      {...props}
    />
  );
}
