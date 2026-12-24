/**
 * FILE: src/pages/NotFound.jsx
 * PURPOSE: Shown for a URL that matches no route, instead of silently going to the home page.
 */
import { Link } from "react-router-dom";

import { EmptyState } from "../components/ui";

export function NotFound({ home = "/" }) {
  return (
    <div className="ca-container ca-page-stack">
      <h1 className="ca-section-title">Page not found</h1>
      <EmptyState title="There is nothing at this address" action={<Link to={home}>Go to the start page</Link>}>
        The link may be old or mistyped.
      </EmptyState>
    </div>
  );
}
