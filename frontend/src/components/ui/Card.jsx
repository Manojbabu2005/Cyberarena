/**
 * FILE: src/components/ui/Card.jsx
 * PURPOSE: White panel with optional header, title, description, content and footer parts.
 * CardTitle is an <h2>, one level below the page title.
 * USED BY: every page, through components/ui/index.js.
 */
import "./Card.css";

export function Card({
  children,
  interactive = false,
  highlighted = false,
  className = "",
  ...rest
}) {
  const classes = [
    "ca-card",
    interactive ? "ca-card--interactive" : "",
    highlighted ? "ca-card--highlighted" : "",
    className,
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <div className={classes} {...rest}>
      {children}
    </div>
  );
}

export function CardHeader({
  children,
  stack = false,
  flushBottom = false,
  className = "",
}) {
  const classes = [
    "ca-card__header",
    stack ? "ca-card__header--stack" : "",
    flushBottom ? "ca-card__header--flush-bottom" : "",
    className,
  ]
    .filter(Boolean)
    .join(" ");
  return <div className={classes}>{children}</div>;
}

export function CardTitle({ children, className = "" }) {
  return <h2 className={`ca-card__title ${className}`}>{children}</h2>;
}

export function CardDescription({ children, className = "" }) {
  return <p className={`ca-card__description ${className}`}>{children}</p>;
}

export function CardContent({ children, className = "" }) {
  return <div className={`ca-card__content ${className}`}>{children}</div>;
}

export function CardFooter({ children, className = "" }) {
  return <div className={`ca-card__footer ${className}`}>{children}</div>;
}
