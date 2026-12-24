/**
 * FILE: src/components/layout/RouteEffects.jsx
 *
 * PURPOSE:
 *   A normal website does three things on every page change that a
 *   single-page app has to do itself:
 *     * the tab title names the page (taken from the page's <h1>)
 *     * the new page starts at the top (not when going back)
 *     * keyboard and screen-reader focus moves to the new content
 */
import { useEffect, useRef } from "react";
import { useLocation, useNavigationType } from "react-router-dom";

import { MAIN_ID } from "./RoutedPage";

const DEFAULT_TITLE = "CyberArena — Cybersecurity Learning & Network Defence Platform";

export function RouteEffects() {
  const { pathname } = useLocation();
  const navigationType = useNavigationType();
  const previous = useRef(pathname);

  useEffect(() => {
    const update = () => {
      const heading = pathname === "/" ? "" : document.querySelector("h1")?.textContent.trim();
      const title = heading ? `${heading} | CyberArena` : DEFAULT_TITLE;
      if (document.title !== title) document.title = title;
    };
    update();
    // The heading often appears later, once the page's data has arrived.
    const observer = new MutationObserver(update);
    observer.observe(document.body, { childList: true, subtree: true, characterData: true });
    return () => observer.disconnect();
  }, [pathname]);

  useEffect(() => {
    if (previous.current === pathname) return;
    previous.current = pathname;
    if (navigationType !== "POP") window.scrollTo(0, 0);
    document.getElementById(MAIN_ID)?.focus({ preventScroll: true });
  }, [pathname, navigationType]);

  return null;
}
