/**
 * FILE: src/components/layout/PublicLayout.jsx
 * PURPOSE: Frame of every page that needs no login: header with navigation
 * (and a drawer on small screens), the page itself, and the footer.
 * USED BY: App.jsx. The page is rendered through RoutedPage (focus, errors).
 */
import { useState } from "react";
import { Link, NavLink } from "react-router-dom";
import { Github, Mail, Menu, X } from "lucide-react";

import { BackendStatus } from "../BackendStatus";
import { Button } from "../ui";
import { Logo } from "../Logo";
import { RoutedPage, SkipLink } from "./RoutedPage";
import "./PublicLayout.css";

const SOURCE_URL = "https://github.com/Manojbabu2005/Cyberarena";

const PUBLIC_NAV = [
  { to: "/", label: "Home", end: true },
  { to: "/learning-paths", label: "Learning Paths" },
  { to: "/courses", label: "Courses" },
  { to: "/pricing", label: "Pricing" },
  { to: "/about", label: "About" },
  { to: "/contact", label: "Contact Us" },
];

export function PublicLayout() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  return (
    <div className="ca-public">
      <SkipLink />
      <header className="ca-public__header">
        <div className="ca-container ca-public__header-inner">
          <Link to="/" aria-label="CyberArena home" onClick={() => setMobileMenuOpen(false)}>
            <Logo />
          </Link>

          <nav className="ca-public__nav" aria-label="Primary">
            {PUBLIC_NAV.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `ca-public__nav-link${isActive ? " ca-public__nav-link--active" : ""}`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="ca-public__auth">
            <Link to="/app/student" className="ca-public__workspace-link">
              <Button variant="ghost" size="sm">
                Workspace
              </Button>
            </Link>
            <Link to="/login">
              <Button variant="ghost" size="sm">
                Log in
              </Button>
            </Link>
            <Link to="/register">
              <Button size="sm">Get started</Button>
            </Link>
          </div>

          <button
            type="button"
            className="ca-public__menu-btn"
            onClick={() => setMobileMenuOpen((prev) => !prev)}
            aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"}
            aria-expanded={mobileMenuOpen}
          >
            {mobileMenuOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>

        {mobileMenuOpen && (
          <div className="ca-public__mobile-drawer">
            <nav className="ca-container ca-public__mobile-nav" aria-label="Mobile navigation">
              {PUBLIC_NAV.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  onClick={() => setMobileMenuOpen(false)}
                  className={({ isActive }) =>
                    `ca-public__mobile-link${isActive ? " ca-public__mobile-link--active" : ""}`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
              <div className="ca-public__mobile-actions">
                <Link to="/app/student" onClick={() => setMobileMenuOpen(false)}>
                  <Button variant="outline" size="sm" fullWidth>
                    My workspace
                  </Button>
                </Link>
                <Link to="/login" onClick={() => setMobileMenuOpen(false)}>
                  <Button variant="secondary" size="sm" fullWidth>
                    Log in
                  </Button>
                </Link>
                <Link to="/register" onClick={() => setMobileMenuOpen(false)}>
                  <Button size="sm" fullWidth>
                    Get started
                  </Button>
                </Link>
              </div>
            </nav>
          </div>
        )}
      </header>

      <RoutedPage className="ca-public__main" />

      <footer className="ca-public__footer">
        <div className="ca-container ca-public__footer-inner">
          <div className="ca-public__footer-brand">
            <Logo size="sm" />
            <p className="ca-public__footer-tag">
              A professional cybersecurity learning and network defence platform.
            </p>
            <div className="ca-public__footer-status">
              <BackendStatus compact />
            </div>
          </div>

          <div className="ca-public__footer-col">
            <h2 className="ca-public__footer-title">Platform</h2>
            <Link to="/learning-paths">Learning Paths</Link>
            <Link to="/courses">Courses</Link>
            <Link to="/pricing">Pricing</Link>
            <Link to="/certificates">Check a certificate</Link>
            <Link to="/app/student">My workspace</Link>
          </div>

          <div className="ca-public__footer-col">
            <h2 className="ca-public__footer-title">Project</h2>
            <Link to="/about">About</Link>
            <Link to="/contact">Contact Us</Link>
            <Link to="/login">Log in</Link>
          </div>

          <div className="ca-public__footer-col">
            <h2 className="ca-public__footer-title">Connect</h2>
            <div className="ca-public__footer-social">
              <a href={SOURCE_URL} target="_blank" rel="noreferrer" aria-label="Source code on GitHub">
                <Github size={18} />
              </a>
              <Link to="/contact" aria-label="Send us a message">
                <Mail size={18} />
              </Link>
            </div>
          </div>
        </div>

        <div className="ca-container ca-public__footer-bottom">
          <span>© {new Date().getFullYear()} CyberArena. All rights reserved.</span>
          <span>Built for learning and lawful security education.</span>
        </div>
      </footer>
    </div>
  );
}
