/**
 * FILE: src/pages/student/LabWorkspace.jsx
 *
 * PURPOSE:
 *   Page 22 — Lab Workspace (Phase 6): instructions, tasks with answers and
 *   hints, the live terminal, timer, status, and Reset / Stop.
 *   CurrentLab (/app/labs/current) forwards to whichever lab is open.
 *
 * HOW IT STAYS CORRECT:
 *   * The server owns the session. This page polls it every 10 seconds and
 *     after every action; it never decides that a lab is still running.
 *   * The timer uses server_time, so a wrong computer clock does not matter.
 *
 * CONNECTIONS: services/labService.js, components/labs/LabTerminal.jsx.
 */
import { lazy, Suspense, useCallback, useEffect, useState } from "react";
import { Link, Navigate, useParams } from "react-router-dom";
import { CheckCircle2, Clock, Lightbulb, Network, RotateCcw, Square, TerminalSquare, Trophy } from "lucide-react";

import { Markdown } from "../../components/learning/Markdown";
import { Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle, EmptyState, Input, Modal, ProgressBar, Spinner } from "../../components/ui";
import { ACTIVE_STATUSES, END_REASON, labs, SESSION_LABEL, SESSION_VARIANT } from "../../services/labService";
import { useAsync } from "../../hooks/useAsync";
import { BackToLabs } from "./LabDetails";
import "./Ctf.css";
import "./Labs.css";

// xterm.js is large: load it only when a workspace is opened.
const LabTerminal = lazy(() => import("../../components/labs/LabTerminal"));
const POLL_MS = 10000;

export function formatRemaining(ms) {
  const total = Math.max(0, Math.floor(ms / 1000));
  const pad = (n) => String(n).padStart(2, "0");
  const h = Math.floor(total / 3600);
  return `${h ? `${h}:` : ""}${pad(Math.floor((total % 3600) / 60))}:${pad(total % 60)}`;
}

function Timer({ session, onExpired }) {
  const [left, setLeft] = useState(null);
  useEffect(() => {
    const offset = Date.parse(session.server_time) - Date.now();
    const end = Date.parse(session.expires_at);
    let fired = false;
    const tick = () => {
      const ms = end - (Date.now() + offset);
      setLeft(ms);
      if (ms <= 0 && !fired) {
        fired = true;
        onExpired();
      }
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, [session.server_time, session.expires_at, onExpired]);
  if (left == null) return null;
  return (
    <span className={`ca-lab-timer${left < 5 * 60000 ? " ca-lab-timer--low" : ""}`} role="timer" aria-label="Time left">
      <Clock size={15} aria-hidden="true" /> {formatRemaining(left)}
    </span>
  );
}

function Task({ task, sessionId, running, onChange }) {
  const [answer, setAnswer] = useState("");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);

  const run = async (action) => {
    setBusy(true);
    try {
      setResult(await action());
      await onChange();
    } catch (err) {
      setResult({ correct: false, message: err.status === 429 ? "Too many attempts. Wait a minute and try again." : err.message });
    } finally {
      setBusy(false);
    }
  };
  const submit = (e) => {
    e.preventDefault();
    if (answer.trim()) run(() => labs.answer(sessionId, task.id, answer));
  };

  return (
    <li className={`ca-lab-task${task.solved ? " ca-lab-task--solved" : ""}`}>
      <div className="ca-lab-task__head">
        <strong>{task.position}. {task.title}</strong>
        {task.solved ? <Badge variant="success"><CheckCircle2 size={12} aria-hidden="true" /> Solved</Badge> : <span className="ca-muted">{task.points} pts</span>}
      </div>
      <Markdown>{task.instructions}</Markdown>
      {!task.solved && (
        <form className="ca-lab-task__form" onSubmit={submit}>
          <Input aria-label={`Answer for task ${task.position}`} value={answer} onChange={(e) => setAnswer(e.target.value)}
            placeholder="Your answer" autoComplete="off" spellCheck={false} maxLength={200} disabled={!running} />
          <Button size="sm" type="submit" disabled={busy || !running || !answer.trim()}>Check</Button>
        </form>
      )}
      {result && <Alert variant={result.correct ? "success" : "error"}>{result.message}</Alert>}
      {task.hint ? (
        <div className="ca-lab-hint"><Lightbulb size={14} aria-hidden="true" /> <Markdown>{task.hint}</Markdown></div>
      ) : task.has_hint && !task.solved && running && (
        <Button size="sm" variant="ghost" disabled={busy} onClick={() => run(async () => { await labs.hint(sessionId, task.id); return null; })}>
          <Lightbulb size={14} aria-hidden="true" /> Show hint
        </Button>
      )}
    </li>
  );
}

function EndedPanel({ session }) {
  return (
    <Card>
      <CardHeader><CardTitle>Lab ended</CardTitle></CardHeader>
      <CardContent>
        <p><Badge variant={SESSION_VARIANT[session.status]}>{SESSION_LABEL[session.status]}</Badge> {END_REASON[session.end_reason]}</p>
        <p>You solved {session.tasks_completed ?? 0} of {session.tasks_total ?? 0} tasks ({session.score_percent ?? 0}%). The machine has been deleted.</p>
        <div className="ca-cm-actions">
          <Link to={`/app/labs/${session.lab.slug}/results`}><Button><Trophy size={14} aria-hidden="true" /> View results</Button></Link>
          <Link to={`/app/labs/${session.lab.slug}`}><Button variant="outline">Lab details</Button></Link>
        </div>
      </CardContent>
    </Card>
  );
}

function Workspace({ initial }) {
  const [session, setSession] = useState(initial);
  const [error, setError] = useState("");
  const [confirming, setConfirming] = useState(null); // "stop" | "reset"
  const [busy, setBusy] = useState("");
  const id = initial.id;
  const active = ACTIVE_STATUSES.has(session.status);
  const running = session.status === "running" && !busy;

  const refresh = useCallback(async () => {
    try {
      setSession(await labs.session(id));
      setError("");
    } catch (err) {
      setError(err.message);
    }
  }, [id]);

  useEffect(() => {
    if (!active || busy) return undefined;
    const timer = setInterval(refresh, POLL_MS);
    return () => clearInterval(timer);
  }, [active, busy, refresh]);

  const act = async (kind) => {
    setConfirming(null);
    setBusy(kind);
    setError("");
    try {
      setSession(await labs[kind](id));
    } catch (err) {
      await refresh();
      setError(err.message);
    } finally {
      setBusy("");
    }
  };

  const allSolved = session.tasks_total > 0 && session.tasks_completed === session.tasks_total;
  return (
    <div className="ca-page-stack">
      <div className="ca-lab-bar">
        <div>
          <Link to={`/app/labs/${session.lab.slug}`} className="ca-ctf-back">Lab details</Link>
          <h1 className="ca-lab-bar__title">{session.lab.title}</h1>
        </div>
        <div className="ca-lab-bar__controls">
          <Badge variant={busy ? "warning" : SESSION_VARIANT[session.status]}>
            {busy ? { stop: "Stopping", reset: "Resetting" }[busy] : SESSION_LABEL[session.status]}
          </Badge>
          {active && <Timer session={session} onExpired={refresh} />}
          {active && (
            <>
              <Link to={`/app/labs/${session.lab.slug}/network`}><Button size="sm" variant="ghost"><Network size={14} aria-hidden="true" /> Network</Button></Link>
              <Button size="sm" variant="outline" disabled={!running} onClick={() => setConfirming("reset")}><RotateCcw size={14} aria-hidden="true" /> Reset</Button>
              <Button size="sm" disabled={!running} onClick={() => (allSolved ? act("stop") : setConfirming("stop"))}>
                <Square size={14} aria-hidden="true" /> {allSolved ? "Finish lab" : "Stop"}
              </Button>
            </>
          )}
        </div>
      </div>
      {error && <Alert variant="error">{error}</Alert>}
      {!active && <EndedPanel session={session} />}
      <div className="ca-lab-layout">
        <Card>
          <CardHeader><CardTitle>Tasks</CardTitle></CardHeader>
          <CardContent>
            <ProgressBar value={session.score_percent ?? 0} label={`${session.tasks_completed ?? 0} of ${session.tasks_total ?? 0} solved`} />
            {active && <details className="ca-lab-instructions" open><summary>Instructions</summary><Markdown>{session.instructions}</Markdown></details>}
            {allSolved && active && <Alert variant="success" title="All tasks solved">Choose “Finish lab” to save your result and free the machine.</Alert>}
            <ol className="ca-lab-tasks">
              {session.tasks.map((t) => <Task key={t.id} task={t} sessionId={id} running={running} onChange={refresh} />)}
            </ol>
          </CardContent>
        </Card>
        {active && (
          <div className="ca-lab-terminal">
            {running ? (
              <Suspense fallback={<Spinner label="Loading terminal…" />}>
                <LabTerminal key={session.reset_count} sessionId={id} onClosed={refresh} />
              </Suspense>
            ) : <Spinner label="Preparing your machine…" />}
            <p className="ca-muted">The lab closes after {session.idle_timeout_minutes} minutes without activity. Shift+Tab leaves the terminal.</p>
          </div>
        )}
      </div>
      <Modal open={!!confirming} onClose={() => setConfirming(null)} title={confirming === "reset" ? "Reset this lab?" : "Stop this lab?"}
        footer={(
          <>
            <Button variant="secondary" size="sm" onClick={() => setConfirming(null)}>Cancel</Button>
            <Button variant="danger" size="sm" onClick={() => act(confirming)}>{confirming === "reset" ? "Reset lab" : "Stop lab"}</Button>
          </>
        )}>
        {confirming === "reset"
          ? "Your machine is replaced by a fresh one and files you created are lost. Solved tasks and the remaining time are kept."
          : "Your machine is deleted and the result is saved as it is now. You can start the lab again later."}
      </Modal>
    </div>
  );
}

function NoSession({ slug }) {
  return (
    <div className="ca-page-stack">
      <BackToLabs />
      <EmptyState icon={TerminalSquare} title="This lab is not running">
        {slug ? <Link to={`/app/labs/${slug}`}>Go to the lab to start it</Link> : <Link to="/app/student/practice-labs">Choose a lab to start</Link>}
      </EmptyState>
    </div>
  );
}

export function LabWorkspace() {
  const { id: slug } = useParams();
  const { data, error, loading } = useAsync(async () => {
    const open = (await labs.get(slug)).active_session;
    return open?.lab.slug === slug ? labs.session(open.id) : null;
  }, [slug]);
  if (loading) return <Spinner label="Opening workspace…" />;
  if (error) return <div className="ca-page-stack"><BackToLabs /><Alert variant="error" title="Could not open the workspace">{error.message}</Alert></div>;
  return data ? <Workspace key={data.id} initial={data} /> : <NoSession slug={slug} />;
}

export function CurrentLab() {
  const { data, error, loading } = useAsync(() => labs.list(), []);
  if (loading) return <Spinner label="Looking for your lab…" />;
  if (error) return <Alert variant="error">{error.message}</Alert>;
  return data.active_session ? <Navigate to={`/app/labs/${data.active_session.lab.slug}/workspace`} replace /> : <NoSession />;
}
