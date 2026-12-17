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
