/**
 * FILE: src/pages/student/Notifications.jsx
 *
 * PURPOSE:
 *   Notification history (spec Part 13): all / unread filter, pagination,
 *   mark read or unread, mark all read, delete. Every signed-in role uses it.
 *   Changes fire a "ca:notifications-changed" event so the header bell
 *   updates its badge immediately.
 */
import { useState } from "react";
import { Link } from "react-router-dom";
import { Bell, Check, Trash2 } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge, Button, Card, CardContent, EmptyState, Spinner } from "../../components/ui";
import { notifications, timeAgo } from "../../services/accountService";
import { useAsync } from "../../hooks/useAsync";
import "./Notifications.css";

const changed = () => window.dispatchEvent(new Event("ca:notifications-changed"));

export function Notifications() {
  const [filter, setFilter] = useState("all");
  const [page, setPage] = useState(1);
  const [actionError, setActionError] = useState("");
  const { data, error, loading, reload } = useAsync(
    () => notifications.list({ unread_only: filter === "unread", page, per_page: 20 }),
    [filter, page],
  );

  const run = async (fn) => {
    setActionError("");
    try {
      await fn();
      changed();
      await reload();
    } catch (err) {
      setActionError(err.message);
    }
  };

  const choose = (value) => {
    setFilter(value);
    setPage(1);
  };

  return (
    <div className="ca-page-stack">
      <PageHeader
        eyebrow="Account"
        title="Notifications"
        description="Updates about your courses, quizzes and account. Choose what you receive in Settings."
        actions={
          data?.unread_count > 0 && (
            <Button variant="outline" onClick={() => run(() => notifications.markAllRead())}>
              <Check size={16} aria-hidden="true" /> Mark all read
            </Button>
          )
        }
      />

      <div className="ca-notif-tabs" role="tablist" aria-label="Filter notifications">
        {[["all", "All"], ["unread", `Unread${data ? ` (${data.unread_count})` : ""}`]].map(([value, label]) => (
          <button key={value} type="button" role="tab" aria-selected={filter === value}
            className={`ca-notif-tab${filter === value ? " ca-notif-tab--active" : ""}`} onClick={() => choose(value)}>
            {label}
          </button>
        ))}
      </div>

      {(error || actionError) && <Alert variant="error">{error?.message || actionError}</Alert>}
      {loading && !data && <Spinner label="Loading notifications…" />}
      {data && data.items.length === 0 && (
        <EmptyState icon={Bell} title={filter === "unread" ? "No unread notifications" : "No notifications yet"}>
          You will be notified about enrolments, quiz results and account changes.
        </EmptyState>
      )}
      {data && data.items.length > 0 && (
        <Card>
          <CardContent>
            <ul className="ca-notif-list">
              {data.items.map((n) => (
                <li key={n.id} className={`ca-notif${n.is_read ? "" : " ca-notif--unread"}`}>
                  <div className="ca-notif__main">
                    <div className="ca-notif__title">
                      {n.link ? <Link to={n.link} onClick={() => !n.is_read && notifications.markRead(n.id).then(changed)}>{n.title}</Link> : n.title}
                      {!n.is_read && <Badge variant="blue">New</Badge>}
                    </div>
                    {n.body && <p className="ca-notif__body">{n.body}</p>}
                    <time className="ca-notif__time" dateTime={n.created_at} title={new Date(n.created_at).toLocaleString()}>{timeAgo(n.created_at)}</time>
                  </div>
                  <div className="ca-notif__actions">
                    <Button size="sm" variant="ghost" onClick={() => run(() => notifications.markRead(n.id, !n.is_read))}>
                      {n.is_read ? "Mark unread" : "Mark read"}
                    </Button>
                    <Button size="sm" variant="ghost" aria-label={`Delete notification: ${n.title}`} onClick={() => run(() => notifications.remove(n.id))}>
                      <Trash2 size={15} aria-hidden="true" />
                    </Button>
                  </div>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}
      {data && data.pagination.pages > 1 && (
        <div className="ca-pager">
          <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</Button>
          <span>Page {data.pagination.page} of {data.pagination.pages}</span>
          <Button size="sm" variant="outline" disabled={page >= data.pagination.pages} onClick={() => setPage((p) => p + 1)}>Next</Button>
        </div>
      )}
    </div>
  );
}
