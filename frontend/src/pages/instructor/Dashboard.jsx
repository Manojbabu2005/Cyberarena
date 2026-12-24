/**
 * FILE: src/pages/instructor/Dashboard.jsx
 *
 * PURPOSE:
 *   Page 26 — instructor overview: own courses, labs and challenges, how
 *   learners do, and what waits for a review or for changes (Phase 7).
 *
 * DATA:
 *   GET /analytics/instructor/overview (only content owned by this user).
 */
import { useState } from "react";
import { Link } from "react-router-dom";

import { PeriodSelect, TrendChart } from "../../components/analytics/Charts";
import { ReviewList } from "../../components/analytics/ReviewList";
import { PageHeader } from "../../components/PageHeader";
import { Alert, Card, CardContent, CardHeader, CardTitle, EmptyState, Spinner, StatCard, Table } from "../../components/ui";
import { useAsync } from "../../hooks/useAsync";
import { analytics, pct, plural } from "../../services/manageService";
import { StatusBadge } from "../shared/ChallengeManagement";

const status = { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> };
const title = (page, header) => ({ key: "title", header, render: (r) => <Link to={`/app/instructor/${page}?edit=${r.id}`}>{r.title}</Link> });

export function InstructorDashboard() {
  const [days, setDays] = useState(30);
  const { data, error, loading } = useAsync(() => analytics.instructor(days), [days]);
  const t = data?.totals;
  return (
    <div className="ca-page-stack">
      <PageHeader eyebrow="Instructor workspace" title="Teaching overview" description="Your courses, labs and challenges, and how learners are doing in them."
        actions={<PeriodSelect value={days} onChange={setDays} />} />
      {error && <Alert variant="error" title="Could not load the overview">{error.message}</Alert>}
      {!data && loading && <Spinner label="Loading overview…" />}
      {data && (
        <div className={`ca-page-stack ${loading ? "ca-refreshing" : ""}`}>
          <div className="ca-grid ca-grid-4">
            <StatCard label="Learners" value={t.learners} caption={plural(t.enrollments, "enrolment")} />
            <StatCard label="Courses" value={t.courses} caption={`${t.published_courses} published`} />
            <StatCard label="Average progress" value={pct(t.average_progress)} caption="Across all enrolments" />
            <StatCard label="Completion rate" value={pct(t.completion_rate)} caption={`${t.completions} completed`} />
          </div>
          <div className="ca-dash-two">
            <Card>
              <CardHeader><CardTitle>New enrolments</CardTitle></CardHeader>
              <CardContent><TrendChart series={data.enrollment_trend} label="New enrolments" unit="enrolments" /></CardContent>
            </Card>
            <Card>
              <CardHeader><CardTitle>In review or needs changes</CardTitle></CardHeader>
              <CardContent><ReviewList items={data.in_review} emptyText="Nothing is in review." /></CardContent>
            </Card>
          </div>
          {data.courses.length === 0 && data.labs.length === 0 && data.challenges.length === 0 && (
            <EmptyState title="Create your first course" action={<Link to="/app/instructor/courses?edit=new">New course</Link>}>Numbers appear here once learners enrol.</EmptyState>
          )}
          {data.courses.length > 0 && (
            <Card>
              <CardHeader><CardTitle>Courses</CardTitle><Link to="/app/instructor/progress">Student progress</Link></CardHeader>
              <CardContent>
                <Table rows={data.courses} columns={[
                  title("courses", "Course"), status, { key: "enrollments", header: "Enrolments" },
                  { key: "average_progress", header: "Average progress", render: (c) => pct(c.average_progress) },
                  { key: "completion_rate", header: "Completed", render: (c) => pct(c.completion_rate) },
                  { key: "quiz_average", header: "Quiz average", render: (c) => pct(c.quiz_average) },
                ]} />
              </CardContent>
            </Card>
          )}
          {(data.labs.length > 0 || data.challenges.length > 0) && (
            <div className="ca-dash-two">
              <Card>
                <CardHeader><CardTitle>Labs</CardTitle></CardHeader>
                <CardContent>
                  <Table rows={data.labs} emptyMessage="No labs yet." columns={[title("labs", "Lab"), status, { key: "learners", header: "Learners" }, { key: "completed", header: "Completed" }]} />
                </CardContent>
              </Card>
              <Card>
                <CardHeader><CardTitle>Challenges</CardTitle></CardHeader>
                <CardContent>
                  <Table rows={data.challenges} emptyMessage="No challenges yet." columns={[title("challenges", "Challenge"), status, { key: "participants", header: "Learners" }, { key: "solves", header: "Solved" }]} />
                </CardContent>
              </Card>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
