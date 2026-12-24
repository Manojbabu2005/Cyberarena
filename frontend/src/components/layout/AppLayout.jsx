/**
 * FILE: src/components/layout/AppLayout.jsx
 *
 * PURPOSE:
 *   Shell for every /app/* page: sidebar + header + the page (RoutedPage.jsx).
 *   Shows a toast for each new badge ("ca:achievements", services/events.js).
 *   Authentication is checked by ProtectedRoute before this renders.
 */
import { useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";

import { Sidebar } from "./Sidebar";
import { AppHeader } from "./AppHeader";
import { RoutedPage, SkipLink } from "./RoutedPage";
import { pushToast, setMobileSidebarOpen } from "../../store/slices/uiSlice";
import "./AppLayout.css";

export function AppLayout() {
  const dispatch = useDispatch();
  const user = useSelector((state) => state.auth.user);
  const mobileOpen = useSelector((state) => state.ui.mobileSidebarOpen);
  const collapsed = useSelector((state) => state.ui.sidebarCollapsed);

  useEffect(() => {
    const show = (e) => e.detail.forEach((a) => dispatch(pushToast({
      title: `Badge earned: ${a.title}`, message: a.points ? `${a.description} +${a.points} points` : a.description, variant: "success" })));
    window.addEventListener("ca:achievements", show);
    return () => window.removeEventListener("ca:achievements", show);
  }, [dispatch]);

  // ProtectedRoute in App.jsx guarantees a user here.
  if (!user) return null;

  return (
    <div className="ca-app">
      <SkipLink />
      {mobileOpen && (
        <div
          className="ca-app__backdrop"
          onClick={() => dispatch(setMobileSidebarOpen(false))}
          aria-hidden="true"
        />
      )}
      <Sidebar />
      <div className={`ca-app__body${collapsed ? " ca-app__body--collapsed" : ""}`}>
        <AppHeader />
        <RoutedPage className="ca-app__main" />
      </div>
    </div>
  );
}