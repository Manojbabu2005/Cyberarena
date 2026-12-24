/**
 * FILE: src/pages/student/Achievements.jsx
 *
 * PURPOSE:
 *   Page 18 — level, badges with progress, streak badges and certificates
 *   (Phase 8). Everything is counted by the server from saved activity; this
 *   page cannot claim anything. Opening it also catches up missed awards.
 */
import { Link } from "react-router-dom";
import { Award } from "lucide-react";

import { BadgeGrid, LevelCard } from "../../components/gamification/Badges";
import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge, Card, CardContent, CardDescription, CardHeader, CardTitle, EmptyState, Spinner, Table } from "../../components/ui";
import { useAsync } from "../../hooks/useAsync";
import { gamification } from "../../services/gamificationService";

function Certificates() {
  const { data, error } = useAsync(() => gamification.certificates(), []);
  return (
    <Card>
      <CardHeader>
        <div>
          <CardTitle>Certificates</CardTitle>
          <CardDescription>You get one automatically when you finish every lesson of a course. Open it to print it or save it as a PDF.</CardDescription>
        </div>
      </CardHeader>
      <CardContent>
        {error && <Alert variant="error">{error.message}</Alert>}
        {!data && !error && <Spinner label="Loading certificates…" />}
        {data && (
          <Table emptyMessage="No certificates yet." rows={data.map((c) => ({ ...c, id: c.code }))} columns={[
            { key: "course", header: "Course", render: (c) => <Link to={`/certificates/${c.code}`}>{c.course_title}</Link> },
            { key: "completed_at", header: "Completed", render: (c) => new Date(c.completed_at).toLocaleDateString() },
            { key: "code", header: "Code", render: (c) => <code>{c.code}</code> },
            { key: "valid", header: "Status", render: (c) => (c.valid ? <Badge variant="success">Valid</Badge> : <><Badge variant="danger">Revoked</Badge> {c.revoked_reason}</>) },
          ]} />
        )}
      </CardContent>
    </Card>
  );
}

export function Achievements() {
  const { data, error } = useAsync(() => gamification.achievements(), []);
  const groups = new Map();
  for (const badge of data?.items || []) groups.set(badge.category_label, [...(groups.get(badge.category_label) || []), badge]);
  return (
    <div className="ca-page-stack">
      <PageHeader eyebrow="Community" title="Achievements" description="Badges and points come from what you actually did: lessons, quizzes, challenges, labs and learning days." />
      {error && <Alert variant="error" title="Could not load your achievements">{error.message}</Alert>}
      {!data && !error && <Spinner label="Loading achievements…" />}
      {data && (
        <>
          {!data.eligible && <Alert variant="info">Instructor and admin accounts do not earn badges or points.</Alert>}
          <Card><CardContent><LevelCard level={data.level} /></CardContent></Card>
          {data.total === 0 ? <EmptyState icon={Award} title="No badges yet">An administrator has not set up any achievements.</EmptyState> : (
            <>
              <p className="ca-insight-meta">{data.earned_count} of {data.total} badges earned</p>
              {[...groups].map(([label, items]) => (
                <section key={label} className="ca-game-group"><h2>{label}</h2><BadgeGrid items={items} /></section>
              ))}
            </>
          )}
        </>
      )}
      <Certificates />
    </div>
  );
}
