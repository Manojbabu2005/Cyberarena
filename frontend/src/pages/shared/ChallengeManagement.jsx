/**
 * FILE: src/pages/shared/ChallengeManagement.jsx
 *
 * PURPOSE:
 *   Page 29 — Challenge Management (Phase 5), shared by instructors and
 *   admins:
 *     * list of challenges with status, solves and success rate
 *     * editor: title, summary, Markdown description, category, difficulty,
 *       points, flag (write-only) and case sensitivity
 *     * hints with point costs
 *     * workflow: instructors submit for review; admins approve / reject /
 *       unpublish; both can archive drafts
 *     * review history and recent submissions (wrong answers only show text)
 *
 *   The backend enforces every rule (ownership, edit locks, roles); this
 *   page only hides buttons that would be refused anyway.
 *
 * FLAG HANDLING:
 *   The current flag is never shown — the API only says `has_flag`. Typing a
 *   new flag replaces it; leaving the field empty keeps it.
 *
 * CONNECTIONS:
 *   services/ctfService.js; wrapped by pages/{instructor,admin}/ChallengeManagement.jsx.
 */
import { useState } from "react";
import { useDispatch } from "react-redux";
import { useSearchParams } from "react-router-dom";
import { ArrowLeft, Plus, Trash2 } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import {
  Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle, EmptyState, FormField, Input, Select, Spinner, Table, Textarea,
} from "../../components/ui";
import { CTF_CATEGORIES, DIFFICULTY_VARIANT, manageCtf } from "../../services/ctfService";
import { DIFFICULTIES } from "../../services/learningService";
import { timeAgo } from "../../services/accountService";
import { pushToast } from "../../store/slices/uiSlice";
import { fieldErrorsFromApi } from "../../utils/formErrors";
import { useAsync } from "../../hooks/useAsync";
import "./ChallengeManagement.css";

const STATUS_VARIANT = { draft: "neutral", pending_review: "warning", published: "success", rejected: "danger", archived: "neutral" };
const STATUS_LABEL = { draft: "Draft", pending_review: "In review", published: "Published", rejected: "Needs changes", archived: "Archived" };
const EDITABLE = new Set(["draft", "rejected"]);

export function StatusBadge({ status }) {
  return <Badge variant={STATUS_VARIANT[status] || "neutral"}>{STATUS_LABEL[status] || status}</Badge>;
}

const EMPTY = { title: "", summary: "", description: "", category: "linux", difficulty: "beginner", points: 100, flag: "", flag_case_sensitive: true };

function ChallengeForm({ challenge, locked, onSaved }) {
  const dispatch = useDispatch();
  const [form, setForm] = useState(() => (challenge ? { ...EMPTY, ...challenge, flag: "" } : EMPTY));
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const set = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.type === "checkbox" ? e.target.checked : e.target.value }));

  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    setErrors({});
    const body = {
      title: form.title.trim(), summary: form.summary, description: form.description, category: form.category,
      difficulty: form.difficulty, points: Number(form.points), flag_case_sensitive: form.flag_case_sensitive,
    };
    if (form.flag.trim()) body.flag = form.flag.trim();
    try {
      const saved = challenge ? await manageCtf.update(challenge.id, body) : await manageCtf.create(body);
      setForm((f) => ({ ...f, flag: "" }));
      dispatch(pushToast({ title: challenge ? "Challenge saved" : "Challenge created", variant: "success" }));
      onSaved(saved);
    } catch (err) {
      setErrors({ ...fieldErrorsFromApi(err), _form: err.message });
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={save} className="ca-cm-form" noValidate>
      {locked && <Alert variant="info">This challenge is in review or published, so only an administrator can edit it.</Alert>}
      {errors._form && <Alert variant="error">{errors._form}</Alert>}
      <fieldset disabled={locked || busy} className="ca-cm-fieldset">
        <FormField id="cm-title" label="Title" required error={errors.title}>
          <Input id="cm-title" value={form.title} onChange={set("title")} maxLength={160} hasError={!!errors.title} />
        </FormField>
        <FormField id="cm-summary" label="Summary" hint="One line shown on the challenge card." error={errors.summary}>
          <Input id="cm-summary" value={form.summary} onChange={set("summary")} maxLength={300} />
        </FormField>
        <FormField id="cm-description" label="Description" hint="Markdown. Give students everything they need to find the flag." error={errors.description}>
          <Textarea id="cm-description" rows={8} value={form.description} onChange={set("description")} />
        </FormField>
        <div className="ca-cm-row">
          <FormField id="cm-category" label="Category" error={errors.category}>
            <Select id="cm-category" value={form.category} onChange={set("category")}>
              {CTF_CATEGORIES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </Select>
          </FormField>
          <FormField id="cm-difficulty" label="Difficulty" error={errors.difficulty}>
            <Select id="cm-difficulty" value={form.difficulty} onChange={set("difficulty")}>
              {DIFFICULTIES.map((d) => <option key={d} value={d}>{d}</option>)}
            </Select>
          </FormField>
          <FormField id="cm-points" label="Points" hint="10–1000" error={errors.points}>
            <Input id="cm-points" type="number" min={10} max={1000} value={form.points} onChange={set("points")} hasError={!!errors.points} />
          </FormField>
        </div>
        <FormField
          id="cm-flag"
          label={challenge?.has_flag ? "Replace flag" : "Flag"}
          hint={challenge?.has_flag ? "A flag is set. It is stored hashed and never shown. Leave empty to keep it." : "Stored as a one-way hash. Example format: CA{...}"}
          error={errors.flag}
        >
          <Input id="cm-flag" value={form.flag} onChange={set("flag")} autoComplete="off" spellCheck={false}
            className="ca-cm-mono" maxLength={200} hasError={!!errors.flag} placeholder={challenge?.has_flag ? "••••••••" : "CA{...}"} />
        </FormField>
        <label className="ca-cm-check">
          <input type="checkbox" checked={form.flag_case_sensitive} onChange={set("flag_case_sensitive")} />
          Flag is case-sensitive
        </label>
      </fieldset>
      {!locked && (
        <div><Button type="submit" disabled={busy}>{busy ? "Saving…" : challenge ? "Save changes" : "Create challenge"}</Button></div>
      )}
    </form>
  );
}

function HintsEditor({ challenge, locked, onChange }) {
  const [draft, setDraft] = useState({ content: "", cost: 0 });
  const [error, setError] = useState("");
  const run = async (fn) => {
    setError("");
    try {
      onChange(await fn());
    } catch (err) {
      setError(err.message);
    }
  };
  const add = (e) => {
    e.preventDefault();
    if (!draft.content.trim()) return;
    run(async () => {
      const updated = await manageCtf.addHint(challenge.id, { content: draft.content.trim(), cost: Number(draft.cost) || 0 });
      setDraft({ content: "", cost: 0 });
      return updated;
    });
  };

  return (
    <Card>
      <CardHeader><CardTitle>Hints</CardTitle></CardHeader>
      <CardContent>
        {error && <Alert variant="error">{error}</Alert>}
        {challenge.hints.length === 0 && <p className="ca-cm-muted">No hints. Hints help beginners; their cost is subtracted from the award.</p>}
        <ol className="ca-cm-hints">
          {challenge.hints.map((h) => (
            <li key={h.id}>
              <span className="ca-cm-hints__text">{h.content}</span>
              <Badge variant={h.cost ? "warning" : "neutral"}>{h.cost ? `−${h.cost} pts` : "Free"}</Badge>
              {!locked && (
                <Button size="sm" variant="ghost" aria-label={`Delete hint ${h.position}`} onClick={() => run(() => manageCtf.deleteHint(h.id))}>
                  <Trash2 size={14} aria-hidden="true" />
                </Button>
              )}
            </li>
          ))}
        </ol>
        {!locked && (
          <form className="ca-cm-hint-form" onSubmit={add}>
            <Input aria-label="New hint" placeholder="New hint (Markdown)" value={draft.content} maxLength={2000}
              onChange={(e) => setDraft((d) => ({ ...d, content: e.target.value }))} />
            <Input aria-label="Hint cost in points" type="number" min={0} max={1000} value={draft.cost}
              onChange={(e) => setDraft((d) => ({ ...d, cost: e.target.value }))} />
            <Button type="submit" size="sm" variant="outline"><Plus size={14} aria-hidden="true" /> Add hint</Button>
          </form>
        )}
      </CardContent>
    </Card>
  );
}

function Workflow({ challenge, isAdmin, onChange, onArchived }) {
  const dispatch = useDispatch();
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const act = async (fn, message) => {
    setBusy(true);
    setError("");
    try {
      const result = await fn();
      dispatch(pushToast({ title: message, variant: "success" }));
      setNote("");
      if (result === "archived") onArchived();
      else onChange(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };
  const s = challenge.status;
  const archive = () => act(async () => { await manageCtf.archive(challenge.id); return "archived"; }, "Challenge archived");

  return (
    <Card>
      <CardHeader><CardTitle>Review and publishing</CardTitle></CardHeader>
      <CardContent>
        <p className="ca-cm-status">Status: <StatusBadge status={s} /></p>
        {error && <Alert variant="error">{error}</Alert>}
        <FormField id="cm-note" label="Note" hint={isAdmin ? "Required when rejecting; sent to the author." : "Optional message for the reviewer."}>
          <Textarea id="cm-note" rows={2} value={note} onChange={(e) => setNote(e.target.value)} maxLength={2000} />
        </FormField>
        <div className="ca-cm-actions">
          {!isAdmin && EDITABLE.has(s) && (
            <Button disabled={busy} onClick={() => act(() => manageCtf.submit(challenge.id, note), "Submitted for review")}>Submit for review</Button>
          )}
          {isAdmin && s !== "published" && (
            <>
              <Button disabled={busy} onClick={() => act(() => manageCtf.review(challenge.id, "approve", note), "Challenge published")}>Approve and publish</Button>
              <Button variant="outline" disabled={busy} onClick={() => act(() => manageCtf.review(challenge.id, "reject", note), "Changes requested")}>Request changes</Button>
            </>
          )}
          {isAdmin && s === "published" && (
            <Button variant="outline" disabled={busy} onClick={() => act(() => manageCtf.unpublish(challenge.id, note), "Challenge unpublished")}>Unpublish</Button>
          )}
          {(isAdmin || EDITABLE.has(s)) && (
            <Button variant="ghost" disabled={busy} onClick={archive}><Trash2 size={14} aria-hidden="true" /> Archive</Button>
          )}
        </div>
        {challenge.approvals.length > 0 && (
          <ul className="ca-cm-history">
            {challenge.approvals.map((a, i) => (
              <li key={i}><strong>{a.action}</strong> by {a.actor || "unknown"} · {timeAgo(a.created_at)}{a.note ? ` — “${a.note}”` : ""}</li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}

function Submissions({ challengeId }) {
  const { data, error, loading } = useAsync(() => manageCtf.submissions(challengeId), [challengeId]);
  if (error) return <Alert variant="error">{error.message}</Alert>;
  if (loading && !data) return <Spinner label="Loading submissions…" />;
  return (
    <Table
      columns={[
        { key: "user", header: "Learner" },
        { key: "correct", header: "Result", render: (s) => <Badge variant={s.correct ? "success" : "danger"}>{s.correct ? "Correct" : "Incorrect"}</Badge> },
        { key: "submitted", header: "Answer", render: (s) => (s.submitted ? <code className="ca-cm-mono">{s.submitted}</code> : "—") },
        { key: "points_awarded", header: "Points", render: (s) => s.points_awarded || "—" },
        { key: "created_at", header: "When", render: (s) => timeAgo(s.created_at) },
      ]}
      rows={data}
      emptyMessage="No attempts yet."
    />
  );
}

function Editor({ id, isAdmin, onBack }) {
  const isNew = id === "new";
  const [, setParams] = useSearchParams();
  const { data: challenge, error, setData } = useAsync(() => (isNew ? Promise.resolve(null) : manageCtf.get(id)), [id]);
  const locked = !!challenge && !isAdmin && !EDITABLE.has(challenge.status);

  if (error) return <Alert variant="error" title="Could not load this challenge">{error.message}</Alert>;
  // Also covers the render right after "new" -> saved id, before the load starts.
  if (!isNew && !challenge) return <Spinner label="Loading challenge…" />;

  return (
    <div className="ca-page-stack">
      <div><Button variant="ghost" size="sm" onClick={onBack}><ArrowLeft size={14} aria-hidden="true" /> All challenges</Button></div>
      <div className="ca-cm-layout">
        <Card>
          <CardHeader><CardTitle>{isNew ? "New challenge" : challenge.title}</CardTitle></CardHeader>
          <CardContent>
            <ChallengeForm key={challenge?.updated_at || "new"} challenge={challenge} locked={locked}
              onSaved={(saved) => (isNew ? setParams({ edit: String(saved.id) }) : setData(saved))} />
          </CardContent>
        </Card>
        {challenge && (
          <div className="ca-page-stack">
            <Workflow challenge={challenge} isAdmin={isAdmin} onChange={setData} onArchived={onBack} />
            <HintsEditor challenge={challenge} locked={locked} onChange={setData} />
            <Card>
              <CardHeader><CardTitle>Statistics</CardTitle></CardHeader>
              <CardContent>
                <dl className="ca-cm-stats">
                  <div><dt>Attempts</dt><dd>{challenge.stats.attempts}</dd></div>
                  <div><dt>Learners</dt><dd>{challenge.stats.participants}</dd></div>
                  <div><dt>Solved by</dt><dd>{challenge.stats.solves}</dd></div>
                  <div><dt>Success rate</dt><dd>{challenge.stats.success_rate}%</dd></div>
                </dl>
              </CardContent>
            </Card>
          </div>
        )}
      </div>
      {challenge && (
        <Card>
          <CardHeader><CardTitle>Recent submissions</CardTitle></CardHeader>
          <CardContent><Submissions challengeId={challenge.id} /></CardContent>
        </Card>
      )}
    </div>
  );
}

export function ChallengeManagement({ role }) {
  const isAdmin = role === "admin";
  const [params, setParams] = useSearchParams();
  const editing = params.get("edit");
  const [status, setStatus] = useState("");
  const { data, error, loading } = useAsync(() => (editing ? Promise.resolve(null) : manageCtf.list(status ? { status } : {})), [status, editing]);

  const columns = [
    { key: "title", header: "Challenge", render: (c) => (
      <button type="button" className="ca-cm-link" onClick={() => setParams({ edit: String(c.id) })}>{c.title}</button>
    ) },
    { key: "category", header: "Category", render: (c) => c.category_label },
    { key: "difficulty", header: "Difficulty", render: (c) => <Badge variant={DIFFICULTY_VARIANT[c.difficulty]}>{c.difficulty}</Badge> },
    { key: "points", header: "Points" },
    { key: "status", header: "Status", render: (c) => <StatusBadge status={c.status} /> },
    { key: "flag", header: "Flag", render: (c) => (c.has_flag ? "Set" : <Badge variant="warning">Missing</Badge>) },
    { key: "solves", header: "Solves", render: (c) => `${c.stats.solves} / ${c.stats.participants}` },
    ...(isAdmin ? [{ key: "author", header: "Author", render: (c) => c.author.name || "—" }] : []),
  ];

  return (
    <div className="ca-page-stack">
      <PageHeader
        eyebrow={isAdmin ? "Administration" : "Teaching"}
        title="Challenge management"
        description={isAdmin
          ? "Review, publish and manage every CTF challenge."
          : "Write CTF challenges, add hints and submit them for review. Flags are stored hashed and never displayed."}
        actions={!editing && <Button onClick={() => setParams({ edit: "new" })}><Plus size={16} aria-hidden="true" /> New challenge</Button>}
      />
      {editing ? (
        <Editor id={editing} isAdmin={isAdmin} onBack={() => setParams({})} />
      ) : (
        <>
          <div className="ca-filters">
            <Select value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Status">
              <option value="">All statuses</option>
              {Object.entries(STATUS_LABEL).filter(([v]) => v !== "archived").map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </Select>
          </div>
          {error && <Alert variant="error">{error.message}</Alert>}
          {loading && !data && <Spinner label="Loading challenges…" />}
          {data && data.length === 0 && !status && (
            <EmptyState title="No challenges yet" action={<Button onClick={() => setParams({ edit: "new" })}>Create the first one</Button>}>
              Challenges start as drafts. {isAdmin ? "Publish them when they are ready." : "Submit them for review when they are ready."}
            </EmptyState>
          )}
          {data && (data.length > 0 || status) && (
            <Card><CardContent><Table columns={columns} rows={data} emptyMessage="No challenges with this status." /></CardContent></Card>
          )}
        </>
      )}
    </div>
  );
}
