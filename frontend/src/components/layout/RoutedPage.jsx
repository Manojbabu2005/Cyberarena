/**
 * FILE: src/components/layout/RoutedPage.jsx
 *
 * PURPOSE:
 *   The <main> area shared by the public site and the app: shows the page of
 *   the current URL, a spinner while its code is loading, and an error
 *   message if it crashes. The header and menu around it stay usable.
 */
import { Suspense } from "react";
import { Outlet, useLocation } from "react-router-dom";

import { ErrorBoundary } from "../ErrorBoundary";
import { Spinner } from "../ui";

export const MAIN_ID = "main-content";

export function SkipLink() {
  return <a className="ca-skip-link" href={`#${MAIN_ID}`}>Skip to main content</a>;
}

export function RoutedPage({ className }) {
  const { pathname } = useLocation();
  return (
    <main id={MAIN_ID} tabIndex={-1} className={className}>
      <ErrorBoundary resetKey={pathname}>
        <Suspense fallback={<Spinner fullPage label="Loading page…" />}>
          <Outlet />
        </Suspense>
      </ErrorBoundary>
    </main>
  );
}
