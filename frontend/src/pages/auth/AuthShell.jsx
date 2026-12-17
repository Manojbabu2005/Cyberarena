import { Link } from "react-router-dom";

import { Logo } from "../../components/Logo";
import { Card, CardContent } from "../../components/ui";
import "./AuthShell.css";

export function AuthShell({ title, subtitle, children, footer }) {
  return (
    <div className="ca-auth">
      <div className="ca-auth__inner">
        <Link to="/" className="ca-auth__logo" aria-label="Back to home">
          <Logo />
        </Link>
        <Card className="ca-auth__card">
          <div className="ca-auth__head">
            <h1 className="ca-auth__title">{title}</h1>
            {subtitle && <p className="ca-auth__subtitle">{subtitle}</p>}
          </div>
          <CardContent>{children}</CardContent>
          {footer && <div className="ca-auth__footer">{footer}</div>}
        </Card>
      </div>
    </div>
  );
}