/**
 * FILE: src/pages/student/ChallengeDetail.jsx
 *
 * PURPOSE:
 *   One CTF challenge (Phase 5): description (safe Markdown), hints that
 *   cost points to unlock, the flag submission form with its result, and the
 *   learner's own attempts.
 *
 * SECURITY:
 *   This page never knows the correct flag. It sends what the learner typed
 *   to POST /ctf/challenges/<slug>/submit and shows the server's verdict.
 *   Locked hints arrive without their text; unlocking asks the server.
 *
 * CONNECTIONS:
 *   services/ctfService.js, components/learning/Markdown.jsx, route
 *   /app/student/ctf/:slug (App.jsx).
 */
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, CheckCircle2, Flag, Lightbulb, Lock, Users } from "lucide-react";

import { Markdown } from "../../components/learning/Markdown";
import { Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle, Input, Spinner } from "../../components/ui";
import { ctf, DIFFICULTY_VARIANT } from "../../services/ctfService";
import { timeAgo } from "../../services/accountService";
import { useAsync } from "../../hooks/useAsync";
import "../../components/PageHeader.css";
import "./Ctf.css";

function Hint({ hint, slug, solved, onUnlocked }) {
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const unlock = async () => {
    setBusy(true);
    setError("");
    try {
      await ctf.unlockHint(slug, hint.id);
      setConfirming(false);
      await onUnlocked();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="ca-hint">
      <div className="ca-hint__head">
        <span>Hint {hint.position}</span>
        {!hint.unlocked && <Badge variant={hint.cost ? "warning" : "neutral"}>{hint.cost ? `−${hint.cost} pts` : "Free"}</Badge>}
      </div>
      {hint.unlocked ? (
        <div className="ca-hint__body"><Markdown>{hint.content}</Markdown></div>
      ) : confirming ? (
        <div className="ca-hint__confirm">
          <span>Unlocking lowers this challenge's award by {hint.cost} points.</span>
          <Button size="sm" onClick={unlock} disabled={busy}>{busy ? "Unlocking…" : "Unlock"}</Button>
          <Button size="sm" variant="ghost" onClick={() => setConfirming(false)}>Cancel</Button>
        </div>
      ) : (
        <Button size="sm" variant="outline" onClick={() => (hint.cost && !solved ? setConfirming(true) : unlock())}>
          <Lock size={14} aria-hidden="true" /> Show hint {hint.position}
        </Button>
      )}
      {error && <Alert variant="error">{error}</Alert>}
    </div>
  );
}

function FlagForm({ challenge, onResult }) {
  const [flag, setFlag] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const submit = async (e) => {
    e.preventDefault();
    if (!flag.trim()) return;
    setBusy(true);
    setError("");
    try {
      const res = await ctf.submit(challenge.slug, flag);
      setResult(res);
      if (res.correct) setFlag("");
      await onResult();
    } catch (err) {
      setResult(null);
      setError(err.status === 429 ? "Too many attempts. Wait a minute before trying again." : err.message);
    } finally {
      setBusy(false);
    }
  };

  const potential = Math.max(challenge.points - challenge.hint_penalty, 0);
  return (
    <form className="ca-flag-form" onSubmit={submit} noValidate>
      <label htmlFor="ca-flag-input" className="ca-sr-only">Flag</label>
      <Input id="ca-flag-input" value={flag} onChange={(e) => setFlag(e.target.value)} placeholder="CA{...}"
        autoComplete="off" spellCheck={false} maxLength={200} />
      <Button type="submit" disabled={busy || !flag.trim()}>
        <Flag size={16} aria-hidden="true" /> {busy ? "Checking…" : "Submit flag"}
      </Button>
      {!challenge.solved && challenge.can_score && (
        <p className="ca-ctf-award">Solving now earns {potential} points{challenge.hint_penalty ? ` (${challenge.hint_penalty} used on hints)` : ""}.</p>
      )}
      {!challenge.can_score && <p className="ca-ctf-award">Staff and authors can test this challenge but do not earn points.</p>}
      {result && (
        <Alert variant={result.correct ? "success" : "error"} title={result.correct ? "Correct" : "Not quite"}>
          {result.message}
        </Alert>
      )}
      {error && <Alert variant="error">{error}</Alert>}
    </form>
  );
}

export function ChallengeDetail() {
  const { slug } = useParams();
  const { data: challenge, error, loading, reload } = useAsync(() => ctf.challenge(slug), [slug]);

  if (loading && !challenge) return <Spinner label="Loading challenge…" />;
  if (error) {
    return (
      <div className="ca-page-stack">
        <Link to="/app/student/ctf" className="ca-ctf-back"><ArrowLeft size={14} aria-hidden="true" /> All challenges</Link>
        <Alert variant="error" title="Could not load this challenge">{error.message}</Alert>
      </div>
    );
  }

  return (
    <div className="ca-page-stack">
      <Link to="/app/student/ctf" className="ca-ctf-back"><ArrowLeft size={14} aria-hidden="true" /> All challenges</Link>
      <div className="ca-section-header">
        <div>
          <div className="ca-page-header__eyebrow">{challenge.category_label}</div>
          <h1 className="ca-section-title">{challenge.title}</h1>
          <div className="ca-ctf-detail__badges">
            <Badge variant={DIFFICULTY_VARIANT[challenge.difficulty] || "neutral"}>{challenge.difficulty}</Badge>
            <Badge variant="blue">{challenge.points} points</Badge>
            <span className="ca-muted"><Users size={14} aria-hidden="true" /> {challenge.solves} solved</span>
            {challenge.solved && (
              <Badge variant="success"><CheckCircle2 size={12} aria-hidden="true" /> Solved
                {challenge.points_awarded != null ? ` · +${challenge.points_awarded}` : ""}</Badge>
            )}
          </div>
        </div>
      </div>

      <div className="ca-ctf-detail">
        <Card>
          <CardHeader><CardTitle>Challenge</CardTitle></CardHeader>
          <CardContent>
            <Markdown>{challenge.description || "_No description._"}</Markdown>
            {challenge.author && <p className="ca-muted">Created by {challenge.author}</p>}
          </CardContent>
        </Card>

        <div className="ca-ctf-detail__side">
          <Card>
            <CardHeader><CardTitle>Submit a flag</CardTitle></CardHeader>
            <CardContent><FlagForm challenge={challenge} onResult={reload} /></CardContent>
          </Card>

          {challenge.hints.length > 0 && (
            <Card>
              <CardHeader><CardTitle><Lightbulb size={16} aria-hidden="true" /> Hints</CardTitle></CardHeader>
              <CardContent>
                {challenge.hints.map((h) => (
                  <Hint key={h.id} hint={h} slug={challenge.slug} solved={challenge.solved} onUnlocked={reload} />
                ))}
              </CardContent>
            </Card>
          )}

          <Card>
            <CardHeader><CardTitle>Your attempts</CardTitle></CardHeader>
            <CardContent>
              {challenge.submissions.length === 0 ? (
                <p className="ca-muted">No attempts yet.</p>
              ) : (
                <ul className="ca-attempts">
                  {challenge.submissions.map((s) => (
                    <li key={s.id}>
                      <span>{s.correct ? <Badge variant="success">Correct</Badge> : <code>{s.submitted}</code>}</span>
                      <span className="ca-muted" title={s.created_at}>{timeAgo(s.created_at)}</span>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
