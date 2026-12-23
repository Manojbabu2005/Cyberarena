/**
 * FILE: src/pages/student/LabDetails.jsx
 *
 * PURPOSE:
 *   Page 21 — Lab Details (Phase 6): description, objectives, prerequisites,
 *   tasks and limits, and the Start button. The server decides whether the
 *   lab may start (published, enrolled, no other lab open, capacity).
 *
 * CONNECTIONS: services/labService.js, LabWorkspace.jsx, LabResults.jsx.
 */
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Play, TerminalSquare } from "lucide-react";

import { Markdown } from "../../components/learning/Markdown";
import { Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle, Spinner } from "../../components/ui";
import { DIFFICULTY_VARIANT } from "../../services/ctfService";
import { labs, MY_STATUS } from "../../services/labService";
import { useAsync } from "../../hooks/useAsync";
import { ActiveLabBanner } from "./PracticeLabs";
import "../../components/PageHeader.css";
import "./Ctf.css";
import "./Labs.css";

export function BackToLabs() {
  return <Link to="/app/student/practice-labs" className="ca-ctf-back"><ArrowLeft size={14} aria-hidden="true" /> All labs</Link>;
}

function StartPanel({ lab }) {
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const workspace = `/app/labs/${lab.slug}/workspace`;
  const active = lab.active_session;

  const start = async () => {
    setBusy(true);
    setError("");
    try {
      await labs.start(lab.slug);
      navigate(workspace);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  if (active?.lab.slug === lab.slug) {
    return <Link to={workspace}><Button><TerminalSquare size={16} aria-hidden="true" /> Open workspace</Button></Link>;
  }
  return (
    <>
      <Button onClick={start} disabled={busy || !!active || !lab.access.allowed}>
        <Play size={16} aria-hidden="true" /> {busy ? "Starting your machine…" : "Start lab"}
      </Button>
      {!lab.access.allowed && (
        <Alert variant="info">{lab.access.reason} {lab.course && <Link to={`/app/student/courses/${lab.course.slug}`}>View course</Link>}</Alert>
      )}
      {error && <Alert variant="error" title="The lab did not start">{error}</Alert>}
    </>
  );
}

export function LabDetails() {
  const { id: slug } = useParams();
  const { data: lab, error, loading } = useAsync(() => labs.get(slug), [slug]);
  if (error) return <div className="ca-page-stack"><BackToLabs /><Alert variant="error" title="Could not load this lab">{error.message}</Alert></div>;
  if (loading || !lab) return <Spinner label="Loading lab…" />;
  const [label, variant] = MY_STATUS[lab.my_status];

  return (
    <div className="ca-page-stack">
      <BackToLabs />
      <div>
        <div className="ca-page-header__eyebrow">{lab.category_label}</div>
        <h1 className="ca-section-title">{lab.title}</h1>
        <div className="ca-ctf-detail__badges">
          <Badge variant={DIFFICULTY_VARIANT[lab.difficulty] || "neutral"}>{lab.difficulty}</Badge>
          <Badge variant="blue">{lab.points} points</Badge>
          <Badge variant={variant}>{label}</Badge>
          {lab.status !== "published" && <Badge variant="warning">Preview — not published</Badge>}
        </div>
      </div>
      {lab.active_session?.lab.slug !== lab.slug && <ActiveLabBanner session={lab.active_session} />}
      <div className="ca-ctf-detail">
        <div className="ca-page-stack">
          <Card>
            <CardHeader><CardTitle>About this lab</CardTitle></CardHeader>
            <CardContent>
              <Markdown>{lab.description}</Markdown>
              {lab.objectives.length > 0 && (<><h3 className="ca-lab-h3">You will learn to</h3><ul>{lab.objectives.map((o) => <li key={o}>{o}</li>)}</ul></>)}
              {lab.prerequisites && (<><h3 className="ca-lab-h3">Before you start</h3><Markdown>{lab.prerequisites}</Markdown></>)}
            </CardContent>
          </Card>
          <Card>
            <CardHeader><CardTitle>Instructions</CardTitle></CardHeader>
            <CardContent><Markdown>{lab.instructions}</Markdown></CardContent>
          </Card>
        </div>
        <div className="ca-ctf-detail__side">
          <Card>
            <CardHeader><CardTitle>Your machine</CardTitle></CardHeader>
            <CardContent>
              <dl className="ca-lab-facts">
                <div><dt>Estimated time</dt><dd>{lab.estimated_minutes} min</dd></div>
                <div><dt>Time limit</dt><dd>{lab.limits.duration_minutes} min</dd></div>
                <div><dt>Machines</dt><dd>{lab.machine_count}</dd></div>
                <div><dt>Memory</dt><dd>{lab.limits.memory_mb} MB each</dd></div>
              </dl>
              <div className="ca-lab-start"><StartPanel lab={lab} /></div>
              <p className="ca-muted">The machine has no internet access and is deleted when the lab ends.</p>
              {lab.my_attempts > 0 && <Link to={`/app/labs/${lab.slug}/results`}>Your results ({lab.my_attempts})</Link>}
            </CardContent>
          </Card>
          <Card>
            <CardHeader><CardTitle>Tasks</CardTitle></CardHeader>
            <CardContent>
              <ol className="ca-lab-tasklist">{lab.tasks.map((t) => <li key={t.position}>{t.title} <span className="ca-muted">{t.points} pts</span></li>)}</ol>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
