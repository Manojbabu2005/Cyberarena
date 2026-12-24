/**
 * FILE: src/pages/admin/Dashboard.jsx
 *
 * PURPOSE:
 *   Page 25 — admin overview: users, activity, content waiting for review,
 *   newest accounts and the latest audit entries (Phase 7).
 *
 * DATA:
 *   GET /analytics/admin/overview; every number is counted from the database.
 *   How each one is defined: docs/INSTRUCTOR_AND_ADMIN_GUIDE.md.
 */
import { useState } from "react";
import { Link } from "react-router-dom";

import { PeriodSelect, TrendChart } from "../../components/analytics/Charts";
import { ReviewList } from "../../components/analytics/ReviewList";
import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge, Card, CardContent, CardHeader, CardTitle, Spinner, StatCard, Table } from "../../components/ui";
import { useAsync } from "../../hooks/useAsync";
import { timeAgo } from "../../services/accountService";
import { analytics, plural } from "../../services/manageService";
import "../../components/analytics/CourseInsights.css";

export function AdminDashboard() {
  const [days, setDays] = useState(30);
  const { data, error, loading } = useAsync(() => analytics.admin(days), [days]);
  const t = data?.totals;
  const kinds = data?.activity_by_type;
  return (
    <div className="ca-page-stack">
      <PageHeader eyebrow="Admin console" title="Platform overview" description="Accounts, learning activity and content that needs a decision."
        actions={<PeriodSelect value={days} onChange={setDays} />} />
      {error && <Alert variant="error" title="Could not load the overview">{error.message}</Alert>}
      {!data && loading && <Spinner label="Loading overview…" />}
      {data && (
        <div className={`ca-page-stack ${loading ? "ca-refreshing" : ""}`}>
          <div className="ca-grid ca-grid-4">
            <StatCard label="Users" value={t.users} caption={`${t.new_users} new in this period`} />
            <StatCard label="Active learners" value={t.active_learners} caption="In this period" />
            <StatCard label="Published courses" value={t.published_courses} caption={plural(t.enrollments, "enrolment")} />
            <StatCard label="Labs running now" value={t.active_labs} caption={`${plural(t.challenges_solved, "challenge solve")} · ${plural(t.instructors, "instructor")}`} />
          </div>
          <Card>
            <CardHeader><CardTitle>Waiting for review ({data.review_queue.length})</CardTitle></CardHeader>
            <CardContent><ReviewList items={data.review_queue} showAuthor emptyText="Nothing is waiting for a review." /></CardContent>
          </Card>
          <div className="ca-dash-two">
            <Card>
              <CardHeader><CardTitle>New accounts</CardTitle></CardHeader>
              <CardContent><TrendChart series={data.registrations} label="New accounts" unit="new accounts" /></CardContent>
            </Card>
            <Card>
              <CardHeader><CardTitle>Learning activity</CardTitle></CardHeader>
              <CardContent>
                <TrendChart series={data.activity} label="Learning activity" unit="actions" />
                <p className="ca-insight-note">{plural(kinds.lessons, "lesson")} completed · {plural(kinds.quizzes, "quiz attempt")} · {plural(kinds.flags, "flag attempt")} · {plural(kinds.labs, "lab")} started</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader><CardTitle>Newest accounts</CardTitle><Link to="/app/admin/users">Manage users</Link></CardHeader>
              <CardContent>
                <Table rows={data.recent_users} columns={[
                  { key: "full_name", header: "Name" },
                  { key: "roles", header: "Role", render: (u) => u.roles.join(", ") },
                  { key: "active", header: "Status", render: (u) => <Badge variant={u.is_active ? "success" : "warning"}>{u.is_active ? "Active" : "Inactive"}</Badge> },
                  { key: "created_at", header: "Joined", render: (u) => timeAgo(u.created_at) },
                ]} />
              </CardContent>
            </Card>
            <Card>
              <CardHeader><CardTitle>Recent platform events</CardTitle><Link to="/app/admin/reports?report=audit">Audit log</Link></CardHeader>
              <CardContent>
                <Table rows={data.recent_activity} emptyMessage="No events recorded yet." columns={[
                  { key: "action", header: "Event", render: (a) => <code>{a.action}</code> },
                  { key: "actor", header: "By", render: (a) => a.actor || "—" },
                  { key: "created_at", header: "When", render: (a) => timeAgo(a.created_at) },
                ]} />
              </CardContent>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}
