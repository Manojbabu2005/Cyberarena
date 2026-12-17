import "./FormElements.css";

export function FormField({ id, label, required = false, hint, error, children }) {
  return (
    <div className="ca-field">
      {label && (
        <label htmlFor={id} className="ca-field__label">
          {label}
          {required && <span className="ca-field__required">*</span>}
        </label>
      )}
      {children}
      {error ? (
        <span className="ca-field__error" role="alert">
          {error}
        </span>
      ) : (
        hint && <span className="ca-field__hint">{hint}</span>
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
