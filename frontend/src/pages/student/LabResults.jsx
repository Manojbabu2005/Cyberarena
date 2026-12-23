/**
 * FILE: src/pages/student/LabResults.jsx
 *
 * PURPOSE:
 *   Page 24 — Lab Results (Phase 6). With a lab in the URL: that lab's
 *   attempts. At /app/labs/results: every lab session of the learner.
 *
 * CONNECTIONS: services/labService.js (sessions).
 */
import { Link, useParams } from "react-router-dom";
import { ListChecks, RotateCcw, Trophy } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge, Spinner, StatCard, Table } from "../../components/ui";
import { timeAgo } from "../../services/accountService";
import { ACTIVE_STATUSES, END_REASON, labs, SESSION_LABEL, SESSION_VARIANT } from "../../services/labService";
import { useAsync } from "../../hooks/useAsync";
import "./Ctf.css";

const minutes = (s) => Math.max(1, Math.round((Date.parse(s.ended_at) - Date.parse(s.started_at)) / 60000));

export function LabResults() {
  const { id: slug } = useParams();
  const { data, error, loading } = useAsync(() => labs.sessions(slug), [slug]);
  if (loading && !data) return <Spinner label="Loading results…" />;
  if (error) return <Alert variant="error" title="Could not load results">{error.message}</Alert>;
  const ended = data.filter((s) => !ACTIVE_STATUSES.has(s.status) && s.status !== "failed");
  const best = ended.length ? Math.max(...ended.map((s) => s.score_percent ?? 0)) : null;

  return (
    <div className="ca-page-stack">
      {slug && <Link to={`/app/labs/${slug}`} className="ca-ctf-back">Lab details</Link>}
      <PageHeader eyebrow="Virtual labs" title={slug && data[0] ? `Results: ${data[0].lab.title}` : "Lab Results"}
        description="Results are saved when a lab ends. Points for a task are awarded once." />
      <div className="ca-ctf-summary">
        <StatCard label="Finished attempts" value={ended.length} icon={RotateCcw} />
        <StatCard label="Completed" value={ended.filter((s) => s.status === "completed").length} icon={Trophy} caption="All tasks solved" />
        <StatCard label="Best score" value={best == null ? "—" : `${best}%`} icon={ListChecks} />
      </div>
      <Table
        columns={[
          ...(slug ? [] : [{ key: "lab", header: "Lab", render: (s) => <Link to={`/app/labs/${s.lab.slug}/results`}>{s.lab.title}</Link> }]),
          { key: "started", header: "Started", render: (s) => <span title={s.started_at}>{timeAgo(s.started_at)}</span> },
          { key: "status", header: "Result", render: (s) => <Badge variant={SESSION_VARIANT[s.status]}>{SESSION_LABEL[s.status]}</Badge> },
          { key: "score", header: "Score", render: (s) => (s.score_percent == null ? "—" : `${s.score_percent}%`) },
          { key: "tasks", header: "Tasks", render: (s) => (s.tasks_total == null ? "—" : `${s.tasks_completed} / ${s.tasks_total}`) },
          { key: "time", header: "Time", render: (s) => (s.ended_at ? `${minutes(s)} min` : "—") },
          { key: "how", header: "How it ended", render: (s) => END_REASON[s.end_reason] || <Link to={`/app/labs/${s.lab.slug}/workspace`}>Open now</Link> },
        ]}
        rows={data}
        emptyMessage="No lab attempts yet."
      />
    </div>
  );
}
