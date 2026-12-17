import { useDispatch, useSelector } from "react-redux";
import { useNavigate } from "react-router-dom";
import { Menu, PanelLeftClose, PanelLeftOpen } from "lucide-react";

import { BackendStatus } from "../BackendStatus";
import { Badge, Select } from "../ui";
import { roleLabel } from "./navConfig";
import { previewLoginAs } from "../../store/slices/authSlice";
import {
  setMobileSidebarOpen,
  toggleSidebarCollapsed,
} from "../../store/slices/uiSlice";
import "./AppHeader.css";

export function AppHeader() {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const user = useSelector((state) => state.auth.user);
  const collapsed = useSelector((state) => state.ui.sidebarCollapsed);
  const mobileOpen = useSelector((state) => state.ui.mobileSidebarOpen);

  const handleRoleSwitch = (e) => {
    const role = e.target.value;
    dispatch(previewLoginAs(role));
    navigate(`/app/${role}`);
  };

  return (
    <header className="ca-app-header">
      <div className="ca-app-header__left">
        <button
          type="button"
          className="ca-app-header__icon-btn ca-app-header__mobile-menu"
          onClick={() => dispatch(setMobileSidebarOpen(!mobileOpen))}
          aria-label="Toggle navigation"
        >
          <Menu size={20} />
        </button>

        <button
          type="button"
          className="ca-app-header__icon-btn ca-app-header__collapse"
          onClick={() => dispatch(toggleSidebarCollapsed())}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <PanelLeftOpen size={20} /> : <PanelLeftClose size={20} />}
        </button>

        <BackendStatus />
      </div>

      <div className="ca-app-header__right">
        {user && (
          <label className="ca-app-header__role-switch">
            <span className="ca-app-header__role-label">Demo role</span>
            <Select
              value={user.role}
              onChange={handleRoleSwitch}
              aria-label="Switch preview role"
            >
              {Object.entries(roleLabel).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </Select>
          </label>
        )}

        {user && (
          <div className="ca-app-header__user">
            <span className="ca-app-header__avatar" aria-hidden="true">
              {user.full_name
                .split(" ")
                .map((n) => n[0])
                .slice(0, 2)
                .join("")
                .toUpperCase()}
            </span>
            <div className="ca-app-header__user-meta">
              <span className="ca-app-header__user-name">{user.full_name}</span>
              <Badge variant="blue">{roleLabel[user.role]}</Badge>
            </div>
          </div>
        )}
      </div>
    </header>
  );
}