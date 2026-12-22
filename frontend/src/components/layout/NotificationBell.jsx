/**
 * FILE: src/components/layout/NotificationBell.jsx
 *
 * PURPOSE:
 *   Bell in the app header: unread badge, dropdown with the latest
 *   notifications, "mark all read", and a link to the full history.
 *
 * DATA FLOW:
 *   Polls GET /me/notifications/unread-count every 60 s and when the tab
 *   regains focus (no websockets yet — documented, not claimed as real-time).
 *   Opening the dropdown loads GET /me/notifications?per_page=6.
 *   Clicking an item marks it read and navigates to its link.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Bell } from "lucide-react";

import { notifications, timeAgo } from "../../services/accountService";
import "./NotificationBell.css";

const POLL_MS = 60_000;

export function NotificationBell() {
  const navigate = useNavigate();
  const [count, setCount] = useState(0);
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState(null);
  const [error, setError] = useState("");
  const rootRef = useRef(null);

  const refreshCount = useCallback(() => {
    notifications.unreadCount().then(setCount).catch(() => {});
  }, []);

  useEffect(() => {
    refreshCount();
    const timer = setInterval(refreshCount, POLL_MS);
    window.addEventListener("focus", refreshCount);
    window.addEventListener("ca:notifications-changed", refreshCount);
    return () => {
      clearInterval(timer);
      window.removeEventListener("focus", refreshCount);
      window.removeEventListener("ca:notifications-changed", refreshCount);
    };
  }, [refreshCount]);

  useEffect(() => {
    if (!open) return undefined;
    const onClick = (e) => rootRef.current && !rootRef.current.contains(e.target) && setOpen(false);
    const onKey = (e) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", onClick);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  const toggle = async () => {
    const next = !open;
    setOpen(next);
    if (next) {
      setError("");
      try {
        const page = await notifications.list({ per_page: 6 });
        setItems(page.items);
        setCount(page.unread_count);
      } catch (err) {
        setError(err.message);
      }
    }
  };

  const openItem = async (item) => {
    setOpen(false);
    if (!item.is_read) {
      await notifications.markRead(item.id).catch(() => {});
      refreshCount();
    }
    if (item.link) navigate(item.link);
  };

  const markAll = async () => {
    await notifications.markAllRead();
    setItems((list) => list?.map((n) => ({ ...n, is_read: true })));
    setCount(0);
  };

  return (
    <div className="ca-bell" ref={rootRef}>
      <button
        type="button"
        className="ca-app-header__icon-btn ca-bell__button"
        onClick={toggle}
        aria-haspopup="true"
        aria-expanded={open}
        aria-label={count ? `Notifications, ${count} unread` : "Notifications"}
      >
        <Bell size={20} />
        {count > 0 && <span className="ca-bell__badge">{count > 99 ? "99+" : count}</span>}
      </button>
      {open && (
        <div className="ca-bell__panel" role="dialog" aria-label="Recent notifications">
          <div className="ca-bell__head">
            <strong>Notifications</strong>
            {count > 0 && <button type="button" className="ca-bell__link" onClick={markAll}>Mark all read</button>}
          </div>
          {error && <p className="ca-bell__empty">{error}</p>}
          {!error && items === null && <p className="ca-bell__empty">Loading…</p>}
          {items?.length === 0 && <p className="ca-bell__empty">You have no notifications yet.</p>}
          <ul className="ca-bell__list">
            {items?.map((item) => (
              <li key={item.id}>
                <button type="button" className={`ca-bell__item${item.is_read ? "" : " ca-bell__item--unread"}`} onClick={() => openItem(item)}>
                  <span className="ca-bell__title">{item.title}</span>
                  {item.body && <span className="ca-bell__body">{item.body}</span>}
                  <span className="ca-bell__time">{timeAgo(item.created_at)}</span>
                </button>
              </li>
            ))}
          </ul>
          <Link className="ca-bell__footer" to="/app/student/notifications" onClick={() => setOpen(false)}>
            View all notifications
          </Link>
        </div>
      )}
    </div>
  );
}
