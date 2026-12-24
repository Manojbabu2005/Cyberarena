/**
 * FILE: src/components/layout/Sidebar.jsx
 *
 * PURPOSE:
 *   Collapsible left navigation for the logged-in app. Shows the menu of the
 *   workspace in the URL (see navConfig.areaFromPath) and a Sign out button
 *   that revokes the server session via the logoutUser thunk.
 */
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import { useDispatch, useSelector } from "react-redux";
import { LogOut } from "lucide-react";

import { Logo } from "../Logo";
import { Badge } from "../ui";
import { NAV_SECTIONS, ROLE_GROUP_ICONS, areaFromPath, roleLabel } from "./navConfig";
import { logoutUser } from "../../store/slices/authSlice";
import { setMobileSidebarOpen } from "../../store/slices/uiSlice";
import "./Sidebar.css";

export function Sidebar() {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const user = useSelector((state) => state.auth.user);
  const collapsed = useSelector((state) => state.ui.sidebarCollapsed);
  const mobileOpen = useSelector((state) => state.ui.mobileSidebarOpen);
  const location = useLocation();

  if (!user) return null;
  const role = areaFromPath(location.pathname);
  const sections = NAV_SECTIONS[role] || [];

  const handleLogout = async () => {
    await dispatch(logoutUser());
    navigate("/login");
  };

  return (
    <aside
      className={`ca-sidebar${collapsed ? " ca-sidebar--collapsed" : ""}${mobileOpen ? " ca-sidebar--mobile-open" : ""}`}
      aria-label="App navigation"
    >
      <div className="ca-sidebar__brand">
        <Logo size="sm" onClick={() => navigate(`/app/${role}`)} />
        {collapsed && <span className="ca-sr-only">CyberArena</span>}
      </div>

      <div className="ca-sidebar__role">
        <Badge variant="blue">{roleLabel[role]} workspace</Badge>
      </div>

      <nav className="ca-sidebar__nav">
        {sections.map((group) => {
          const GroupIcon = ROLE_GROUP_ICONS[group.label];
          return (
            <div key={group.label} className="ca-sidebar__group">
              <div className="ca-sidebar__group-label">
                {!collapsed && (
                  <>
                    {GroupIcon && <GroupIcon size={13} />}
                    <span>{group.label}</span>
                  </>
                )}
              </div>
              <ul className="ca-sidebar__list">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  return (
                    <li key={item.to}>
                      <NavLink
                        to={item.to}
                        end={item.end}
                        onClick={() => dispatch(setMobileSidebarOpen(false))}
                        className={({ isActive }) =>
                          `ca-sidebar__link${isActive ? " ca-sidebar__link--active" : ""}`
                        }
                        title={collapsed ? item.label : undefined}
                        aria-label={collapsed ? item.label : undefined}
                      >
                        <Icon size={18} className="ca-sidebar__link-icon" />
                        {!collapsed && <span>{item.label}</span>}
                      </NavLink>
                    </li>
                  );
                })}
              </ul>
            </div>
          );
        })}
      </nav>

      <div className="ca-sidebar__footer">
        <button type="button" className="ca-sidebar__logout" onClick={handleLogout} aria-label="Sign out">
          <LogOut size={18} aria-hidden="true" />
          {!collapsed && <span>Sign out</span>}
        </button>
      </div>
    </aside>
  );
}