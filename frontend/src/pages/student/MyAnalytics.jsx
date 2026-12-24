/**
 * FILE: src/pages/student/MyAnalytics.jsx
 * PURPOSE: The learner's own statistics (spec Part 14, Phase 8). The charts
 * cover the chosen period, the tables cover all time. "—" = nothing to calculate.
 */
import { useState } from "react";
import { Link } from "react-router-dom";
import { Boxes, Trophy } from "lucide-react";

import { PeriodSelect, TrendChart } from "../../components/analytics/Charts";
import { PageHeader } from "../../components/PageHeader";
import { Alert, Card, CardContent, CardDescription, CardHeader, CardTitle, ProgressBar, Spinner, StatCard, Table } from "../../components/ui";
import { useAsync } from "../../hooks/useAsync";
import { gamification } from "../../services/gamificationService";
import { pct, plural } from "../../services/manageService";

const Panel = ({ title, note, children }) => (
  <Card>
    <CardHeader><div><CardTitle>{title}</CardTitle><CardDescription>{note}</CardDescription></div></CardHeader>
    <CardContent>{children}</CardContent>
  </Card>
);

export function MyAnalytics() {
  const [days, setDays] = useState(30);
  const { data, error, loading } = useAsync(() => gamification.analytics(days), [days]);
  return (
    <div className="ca-page-stack">
      <PageHeader eyebrow="Overview" title="My analytics" description="Your own learning in numbers. Only you can see this page." actions={<PeriodSelect value={days} onChange={setDays} />} />
      {error && <Alert variant="error" title="Could not load your analytics">{error.message}</Alert>}
      {!data && !error && <Spinner label="Loading analytics…" />}
      {data && (
        <div className={`ca-page-stack ${loading ? "ca-refreshing" : ""}`}>
          <div className="ca-grid ca-grid-3">
            <StatCard label="Level" value={data.level.level} caption={`${data.level.name} · ${data.level.points} points`} icon={Trophy} />
            <StatCard label="Labs completed" value={`${data.labs.completed} of ${data.labs.available}`} caption={plural(data.labs.sessions, "session")} icon={Boxes} />
            <StatCard label="Average lab score" value={pct(data.labs.average_best_score)} caption="Best session per lab" />
          </div>
          <div className="ca-dash-two">
            <Panel title="Points earned" note="In the chosen period"><TrendChart series={data.points} label="Points earned" unit="points" /></Panel>
            <Panel title="Learning activity" note="Lessons and quiz attempts in the chosen period"><TrendChart series={data.activity} label="Learning activity" unit="actions" /></Panel>
          </div>
          <Panel title="Course progress" note="All time">
            <Table emptyMessage="You are not enrolled in a course." rows={data.courses.map((c) => ({ ...c, id: c.slug }))} columns={[
              { key: "title", header: "Course", render: (c) => <Link to={`/app/student/courses/${c.slug}`}>{c.title}</Link> },
              { key: "lessons", header: "Lessons", render: (c) => `${c.completed_lessons} of ${c.total_lessons}` },
              { key: "progress", header: "Progress", render: (c) => <ProgressBar value={c.progress_percent} label={`${c.title} progress`} size="sm" /> },
            ]} />
          </Panel>
          <Panel title="Quiz performance" note="All time, best attempt per quiz">
            <Table emptyMessage="No quizzes taken yet." rows={data.quizzes.map((q) => ({ ...q, id: q.slug }))} columns={[
              { key: "title", header: "Course" }, { key: "passed", header: "Passed", render: (q) => `${q.passed} of ${q.quizzes}` },
              { key: "attempts", header: "Attempts" }, { key: "average_best", header: "Average score", render: (q) => pct(q.average_best) },
            ]} />
          </Panel>
          <Panel title="Challenge performance" note="All time. Accuracy = correct flags ÷ flags submitted">
            <Table emptyMessage="No challenges have been published yet." rows={data.challenges.map((c) => ({ ...c, id: c.category }))} columns={[
              { key: "label", header: "Category" }, { key: "solved", header: "Solved", render: (c) => `${c.solved} of ${c.available}` },
              { key: "attempts", header: "Attempts" }, { key: "accuracy", header: "Accuracy", render: (c) => pct(c.accuracy) },
            ]} />
          </Panel>
        </div>
      )}
    </div>
  );
}
