/**
 * FILE: src/components/analytics/CourseInsights.jsx
 *
 * PURPOSE:
 *   Statistics of one course (enrolments, progress per lesson, quizzes) and
 *   the table of its learners with a lesson-by-lesson view (Phase 7).
 *
 * CONNECTIONS:
 *   pages/shared/CourseManagement ("Analytics" tab), pages/instructor/StudentProgress.
 */
import { useState } from "react";

import { Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle, Input, Modal, ProgressBar, Select, Spinner, StatCard, Table } from "../ui";
import { useAsync } from "../../hooks/useAsync";
import { timeAgo } from "../../services/accountService";
import { analytics, LEARNER_STATUS, pct, plural } from "../../services/manageService";
import { PeriodSelect, TrendChart } from "./Charts";
import "./CourseInsights.css";

function LearnerBadge({ status }) {
  const [label, variant] = LEARNER_STATUS[status];
  return <Badge variant={variant}>{label}</Badge>;
}

export function CourseInsights({ courseId }) {
  const [days, setDays] = useState(30);
  const { data, error, loading } = useAsync(() => analytics.course(courseId, days), [courseId, days]);
  if (error) return <Alert variant="error" title="Could not load the statistics">{error.message}</Alert>;
  if (!data) return <Spinner label="Loading statistics…" />;
  const t = data.totals;
  return (
    <div className={`ca-page-stack ${loading ? "ca-refreshing" : ""}`}>
      <div className="ca-grid ca-grid-4">
        <StatCard label="Enrolments" value={t.enrollments} caption="All time" />
        <StatCard label="Completion rate" value={pct(t.completion_rate)} caption={`${t.completions} completed`} />
        <StatCard label="Average progress" value={pct(t.average_progress)} caption={plural(t.lessons, "lesson")} />
        <StatCard label="Quiz average" value={pct(t.quiz_average)} caption="Best score per learner" />
      </div>
      <Card>
        <CardHeader><CardTitle>New enrolments</CardTitle><PeriodSelect value={days} onChange={setDays} /></CardHeader>
        <CardContent><TrendChart series={data.enrollment_trend} label="New enrolments" unit="enrolments" /></CardContent>
      </Card>
      <Card>
        <CardHeader><CardTitle>Lesson completion</CardTitle></CardHeader>
        <CardContent>
          {data.lessons.length === 0 ? <p className="ca-chart__empty">This course has no lessons yet.</p> : (
            <ol className="ca-insight-lessons">
              {data.lessons.map((l) => (
                <li key={l.id}><span>{l.title}</span><ProgressBar value={l.percent || 0} label={`${l.title} completed by`} showValue={false} />
                  <span className="ca-insight-lessons__value">{l.completed} of {t.enrollments}</span></li>
              ))}
            </ol>
          )}
        </CardContent>
      </Card>
      {data.quizzes.length > 0 && (
        <Card>
          <CardHeader><CardTitle>Quiz performance</CardTitle></CardHeader>
          <CardContent>
            <Table rows={data.quizzes} columns={[
              { key: "title", header: "Quiz" }, { key: "learners", header: "Learners" }, { key: "attempts", header: "Attempts" },
              { key: "pass_rate", header: "Passed", render: (q) => pct(q.pass_rate) }, { key: "average_best", header: "Average best score", render: (q) => pct(q.average_best) },
            ]} />
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function LearnerModal({ courseId, learner, onClose }) {
  const { data, error } = useAsync(() => analytics.learner(courseId, learner.id), [courseId, learner.id]);
  return (
    <Modal open onClose={onClose} title={learner.full_name}>
      {error && <Alert variant="error">{error.message}</Alert>}
      {!data && !error && <Spinner label="Loading progress…" />}
      {data && (
        <>
          <p className="ca-insight-meta"><LearnerBadge status={data.status} /> Enrolled {timeAgo(data.enrolled_at)} · last active {timeAgo(data.last_activity_at) || "never"}</p>
          <Table rows={data.lessons} columns={[
            { key: "title", header: "Lesson" },
            { key: "completed_at", header: "Completed", render: (l) => (l.completed_at ? timeAgo(l.completed_at) : "Not yet") },
            { key: "quiz", header: "Quiz", render: (l) => (!l.has_quiz ? "—" : l.quiz_attempts ? `${pct(l.quiz_best)} best of ${l.quiz_attempts}` : "Not taken") },
          ]} />
        </>
      )}
    </Modal>
  );
}

export function LearnerTable({ courseId }) {
  const [filters, setFilters] = useState({ search: "", status: "", page: 1 });
  const [text, setText] = useState("");
  const [open, setOpen] = useState(null);
  const { data, error, loading } = useAsync(
    () => analytics.learners(courseId, { page: filters.page, ...(filters.search && { search: filters.search }), ...(filters.status && { status: filters.status }) }),
    [courseId, filters]
  );
  const pages = data?.pagination;
  return (
    <Card>
      <CardHeader><CardTitle>Learners</CardTitle></CardHeader>
      <CardContent>
        <form className="ca-insight-filters" role="search" onSubmit={(e) => { e.preventDefault(); setFilters((f) => ({ ...f, search: text.trim(), page: 1 })); }}>
          <Input aria-label="Search learners by name" placeholder="Search by name" value={text} onChange={(e) => setText(e.target.value)} maxLength={100} />
          <Select aria-label="Filter by status" value={filters.status} onChange={(e) => setFilters((f) => ({ ...f, status: e.target.value, page: 1 }))}>
            <option value="">All learners</option>
            {Object.entries(LEARNER_STATUS).map(([key, [label]]) => <option key={key} value={key}>{label}{data ? ` (${data.summary[key]})` : ""}</option>)}
          </Select>
          <Button type="submit" variant="outline">Search</Button>
        </form>
        {error && <Alert variant="error">{error.message}</Alert>}
        {!data && loading && <Spinner label="Loading learners…" />}
        {data && (
          <div className={loading ? "ca-refreshing" : ""}>
            <Table rows={data.items} emptyMessage="No learners match." columns={[
              { key: "name", header: "Learner", render: (l) => <button type="button" className="ca-cm-link" onClick={() => setOpen(l)}>{l.full_name}</button> },
              { key: "status", header: "Status", render: (l) => <LearnerBadge status={l.status} /> },
              { key: "progress", header: "Progress", render: (l) => <ProgressBar value={l.progress_percent} label={`Progress of ${l.full_name}`} size="sm" /> },
              { key: "lessons", header: "Lessons", render: (l) => `${l.completed_lessons} / ${l.total_lessons}` },
              { key: "quiz", header: "Quiz average", render: (l) => pct(l.quiz_average) },
              { key: "active", header: "Last active", render: (l) => timeAgo(l.last_activity_at) || "—" },
            ]} />
            <p className="ca-insight-note">“Needs attention” means no activity for {data.inactive_days} days in an unfinished course.</p>
          </div>
        )}
        {pages && pages.pages > 1 && (
          <div className="ca-insight-pager">
            <Button size="sm" variant="outline" disabled={pages.page <= 1} onClick={() => setFilters((f) => ({ ...f, page: f.page - 1 }))}>Previous</Button>
            <span>Page {pages.page} of {pages.pages} · {plural(pages.total, "learner")}</span>
            <Button size="sm" variant="outline" disabled={pages.page >= pages.pages} onClick={() => setFilters((f) => ({ ...f, page: f.page + 1 }))}>Next</Button>
          </div>
        )}
        {open && <LearnerModal courseId={courseId} learner={open} onClose={() => setOpen(null)} />}
      </CardContent>
    </Card>
  );
}
