/**
 * FILE: src/pages/auth/AuthShell.jsx
 * PURPOSE: Centred card around the login, register and password pages.
 * USED BY: pages/auth/ForgotPassword.jsx, pages/auth/Login.jsx, pages/auth/Register.jsx, pages/auth/ResetPassword.jsx and 1 more.
 */
import { Link } from "react-router-dom";

import { Logo } from "../../components/Logo";
import { MAIN_ID } from "../../components/layout/RoutedPage";
import { Card, CardContent } from "../../components/ui";
import "./AuthShell.css";

export function AuthShell({ title, subtitle, children, footer }) {
  return (
    <main id={MAIN_ID} tabIndex={-1} className="ca-auth">
      <div className="ca-auth__inner">
        <Link to="/" className="ca-auth__logo" aria-label="CyberArena, back to home">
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
    </main>
  );
}