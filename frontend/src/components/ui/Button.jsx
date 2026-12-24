/**
 * FILE: src/components/ui/Button.jsx
 * PURPOSE: The one button of the app. type is "button" by default, so it never submits a
 * form by accident; pass type="submit" for that. Other props go to <button>.
 * USED BY: every page, through components/ui/index.js.
 */
import "./Button.css";

export function Button({
  children,
  variant = "primary",
  size = "md",
  fullWidth = false,
  type = "button",
  className = "",
  ...rest
}) {
  const classes = [
    "ca-btn",
    `ca-btn--${variant}`,
    `ca-btn--${size}`,
    fullWidth ? "ca-btn--full" : "",
    className,
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <button type={type} className={classes} {...rest}>
      {children}
    </button>
  );
}
