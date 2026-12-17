import { Navigate, Outlet } from "react-router-dom";
import { useDispatch, useSelector } from "react-redux";

import { Sidebar } from "./Sidebar";
import { AppHeader } from "./AppHeader";
import { setMobileSidebarOpen } from "../../store/slices/uiSlice";
import "./AppLayout.css";

export function AppLayout() {
  const dispatch = useDispatch();
  const user = useSelector((state) => state.auth.user);
  const mobileOpen = useSelector((state) => state.ui.mobileSidebarOpen);
  const collapsed = useSelector((state) => state.ui.sidebarCollapsed);

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  return (
    <div className="ca-app">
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
        <main className="ca-app__main">
          <Outlet />
        </main>
      </div>
    </div>
  );
}