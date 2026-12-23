/**
 * FILE: src/pages/shared/LabManagement.jsx
 *
 * PURPOSE:
 *   Page 28 — Lab Management (Phase 6), shared by instructors and admins:
 *     * list with status and usage; editor for the definition, environment
 *       template, limits and tasks; review workflow; sessions of a lab
 *     * admins also see every running session and can stop it
 *
 *   Authors pick a template from the server's allow-list. There is no field
 *   for an image or command, and the server enforces every limit again.
 *
 * ANSWERS: fixed answers are write-only (`has_answer`); empty keeps the old one.
 *
 * CONNECTIONS:
 *   services/labService.js; wrapped by pages/{instructor,admin}/LabManagement.jsx.
 */
import { useState } from "react";
import { useDispatch } from "react-redux";
import { useSearchParams } from "react-router-dom";
import { ArrowLeft, Plus, Trash2 } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import {
  Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle, EmptyState, FormField, Input, Select, Spinner, Table, Textarea,
} from "../../components/ui";
import { timeAgo } from "../../services/accountService";
import { DIFFICULTIES } from "../../services/learningService";
import { ACTIVE_STATUSES, manageLabs, SESSION_LABEL, SESSION_VARIANT } from "../../services/labService";
import { pushToast } from "../../store/slices/uiSlice";
import { fieldErrorsFromApi } from "../../utils/formErrors";
import { useAsync } from "../../hooks/useAsync";
import { StatusBadge } from "./ChallengeManagement";
import "./ChallengeManagement.css";

const EDITABLE = new Set(["draft", "rejected"]);
const EMPTY = {
  title: "", summary: "", description: "", objectives: "", prerequisites: "", instructions: "", category: "linux-fundamentals",
  difficulty: "beginner", estimated_minutes: 30, template_key: "linux-files", duration_minutes: 60, cpu_millis: 500, memory_mb: 128, course_id: "",
};
const NUMBERS = ["estimated_minutes", "duration_minutes", "cpu_millis", "memory_mb"];
let nextKey = 0;
const taskRow = (t = {}) => ({
  key: `t${nextKey++}`, id: t.id ?? null, title: t.title || "", instructions: t.instructions || "", hint: t.hint || "",
  points: t.points ?? 10, answer: "", has_answer: !!t.has_answer, token_key: t.token_key || "",
});

/** The first readable message, however deeply marshmallow nested it. */
export function firstMessage(value) {
  if (value == null || typeof value === "string") return value || "";
  return firstMessage(Object.values(value)[0]);
}

function TaskEditor({ task, index, tokens, onChange, onRemove }) {
  const id = (name) => `lm-${task.key}-${name}`;
  const set = (field) => (e) => onChange({ ...task, [field]: e.target.value });
  return (
    <fieldset className="ca-lm-task">
      <legend>Task {index + 1}</legend>
      <FormField id={id("title")} label="Task title" required><Input id={id("title")} value={task.title} onChange={set("title")} maxLength={160} /></FormField>
      <FormField id={id("instructions")} label="Question (Markdown)"><Textarea id={id("instructions")} rows={2} value={task.instructions} onChange={set("instructions")} /></FormField>
      <div className="ca-cm-row">
        <FormField id={id("kind")} label="Checked by">
          <Select id={id("kind")} value={task.token_key} onChange={set("token_key")}>
            <option value="">Fixed answer</option>
            {tokens.map((t) => <option key={t} value={t}>Session flag: {t}</option>)}
          </Select>
        </FormField>
        <FormField id={id("answer")} label="Answer" hint={task.token_key ? "Different for every session." : task.has_answer ? "Set. Leave empty to keep it." : "Not case-sensitive. Stored hashed."}>
          <Input id={id("answer")} value={task.token_key ? "" : task.answer} onChange={set("answer")} disabled={!!task.token_key} autoComplete="off" maxLength={200} />
        </FormField>
        <FormField id={id("points")} label="Points"><Input id={id("points")} type="number" min={0} max={100} value={task.points} onChange={set("points")} /></FormField>
      </div>
      <FormField id={id("hint")} label="Hint (optional)"><Input id={id("hint")} value={task.hint} onChange={set("hint")} maxLength={2000} /></FormField>
      <div><Button type="button" size="sm" variant="ghost" onClick={onRemove} aria-label={`Remove task ${index + 1}`}><Trash2 size={14} aria-hidden="true" /> Remove</Button></div>
    </fieldset>
  );
}

function LabForm({ lab, options, locked, onSaved }) {
  const dispatch = useDispatch();
  const [form, setForm] = useState(() => (lab
    ? { ...EMPTY, ...lab, objectives: lab.objectives.join("\n"), course_id: lab.course_id ?? "" } : EMPTY));
  const [tasks, setTasks] = useState(() => (lab ? lab.tasks.map(taskRow) : [taskRow()]));
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const set = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }));
  const template = options.templates.find((t) => t.key === form.template_key);
  const max = options.maximums;

  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    setErrors({});
    const body = Object.fromEntries(Object.keys(EMPTY).map((k) => [k, NUMBERS.includes(k) ? Number(form[k]) : form[k]]));
    body.objectives = form.objectives.split("\n").map((o) => o.trim()).filter(Boolean);
    body.course_id = form.course_id === "" ? null : Number(form.course_id);
    body.tasks = tasks.map((t) => ({
      id: t.id, title: t.title.trim(), instructions: t.instructions, hint: t.hint, points: Number(t.points),
      ...(t.token_key ? { token_key: t.token_key } : t.answer.trim() ? { answer: t.answer.trim() } : {}),
    }));
    try {
      const saved = lab ? await manageLabs.update(lab.id, body) : await manageLabs.create(body);
      dispatch(pushToast({ title: lab ? "Lab saved" : "Lab created", variant: "success" }));
      onSaved(saved);
    } catch (err) {
      setErrors({ ...fieldErrorsFromApi(err), tasks: firstMessage(err.details?.tasks), _form: err.message });
      setBusy(false);
    }
  };

  const text = (field, label, props = {}, Control = Input, hint) => (
    <FormField id={`lm-${field}`} label={label} hint={hint} error={errors[field]} required={props.required}>
      <Control id={`lm-${field}`} value={form[field]} onChange={set(field)} {...props} required={undefined} />
    </FormField>
  );

  return (
    <form onSubmit={save} className="ca-cm-form" noValidate>
      {locked && <Alert variant="info">This lab is in review or published, so only an administrator can edit it.</Alert>}
      {errors._form && <Alert variant="error">{errors._form}</Alert>}
      <fieldset disabled={locked || busy} className="ca-cm-fieldset">
        {text("title", "Title", { required: true, maxLength: 160 })}
        {text("summary", "Summary", { maxLength: 300 })}
        {text("description", "Description", { rows: 4 }, Textarea, "Markdown.")}
        {text("objectives", "Learning objectives", { rows: 3 }, Textarea, "One per line.")}
        {text("prerequisites", "Prerequisites", { rows: 2 }, Textarea)}
        {text("instructions", "Instructions", { rows: 5 }, Textarea, "Markdown, shown beside the terminal.")}
        <div className="ca-cm-row">
          <FormField id="lm-category" label="Category" error={errors.category}>
            <Select id="lm-category" value={form.category} onChange={set("category")}>{options.categories.map((c) => <option key={c.slug} value={c.slug}>{c.label}</option>)}</Select>
          </FormField>
          <FormField id="lm-difficulty" label="Difficulty">
            <Select id="lm-difficulty" value={form.difficulty} onChange={set("difficulty")}>{DIFFICULTIES.map((d) => <option key={d} value={d}>{d}</option>)}</Select>
          </FormField>
          <FormField id="lm-course" label="Only for course" error={errors.course_id}>
            <Select id="lm-course" value={form.course_id} onChange={set("course_id")}>
              <option value="">Everyone</option>
              {options.courses.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
            </Select>
          </FormField>
        </div>
        <FormField id="lm-template" label="Environment" error={errors.template_key}
          hint={template && `${template.machines.join(" + ")} · ${template.networked ? "private network" : "no network"}`}>
          <Select id="lm-template" value={form.template_key} onChange={set("template_key")}>{options.templates.map((t) => <option key={t.key} value={t.key}>{t.label}</option>)}</Select>
        </FormField>
        <div className="ca-cm-row ca-lm-limits">
          {text("estimated_minutes", "Estimated minutes", { type: "number", min: 5, max: max.duration_minutes })}
          {text("duration_minutes", "Time limit (min)", { type: "number", min: 5, max: max.duration_minutes }, Input, `Up to ${max.duration_minutes}`)}
          {text("memory_mb", "Memory per machine (MB)", { type: "number", min: max.min_memory_mb, max: max.memory_mb }, Input, `${max.min_memory_mb}–${max.memory_mb}`)}
          {text("cpu_millis", "CPU (1000 = 1 core)", { type: "number", min: 100, max: max.cpu_millis }, Input, `100–${max.cpu_millis}`)}
        </div>
        <h3 className="ca-lm-heading">Tasks</h3>
        {errors.tasks && <Alert variant="error">{errors.tasks}</Alert>}
        {tasks.map((task, i) => (
          <TaskEditor key={task.key} task={task} index={i} tokens={template?.tokens || []}
            onChange={(next) => setTasks((all) => all.map((t) => (t.key === task.key ? next : t)))}
            onRemove={() => setTasks((all) => all.filter((t) => t.key !== task.key))} />
        ))}
        <div><Button type="button" size="sm" variant="outline" onClick={() => setTasks((all) => [...all, taskRow()])}><Plus size={14} aria-hidden="true" /> Add task</Button></div>
      </fieldset>
      {!locked && <div><Button type="submit" disabled={busy}>{busy ? "Saving…" : lab ? "Save changes" : "Create lab"}</Button></div>}
    </form>
  );
}

function Workflow({ lab, isAdmin, onChange, onArchived }) {
  const dispatch = useDispatch();
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const act = async (fn, message, done = onChange) => {
    setBusy(true);
    setError("");
    try {
      const result = await fn();
      dispatch(pushToast({ title: message, variant: "success" }));
      setNote("");
      done(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };
  const s = lab.status;
  return (
    <Card>
      <CardHeader><CardTitle>Review and publishing</CardTitle></CardHeader>
      <CardContent>
        <p className="ca-cm-status">Status: <StatusBadge status={s} /></p>
        {error && <Alert variant="error">{error}</Alert>}
        <FormField id="lm-note" label="Note" hint={isAdmin ? "Required when requesting changes; sent to the author." : "Optional message for the reviewer."}>
          <Textarea id="lm-note" rows={2} value={note} onChange={(e) => setNote(e.target.value)} maxLength={2000} />
        </FormField>
        <div className="ca-cm-actions">
          {!isAdmin && EDITABLE.has(s) && <Button disabled={busy} onClick={() => act(() => manageLabs.submit(lab.id, note), "Submitted for review")}>Submit for review</Button>}
          {isAdmin && s !== "published" && (
            <>
              <Button disabled={busy} onClick={() => act(() => manageLabs.review(lab.id, "approve", note), "Lab published")}>Approve and publish</Button>
              <Button variant="outline" disabled={busy} onClick={() => act(() => manageLabs.review(lab.id, "reject", note), "Changes requested")}>Request changes</Button>
            </>
          )}
          {isAdmin && s === "published" && <Button variant="outline" disabled={busy} onClick={() => act(() => manageLabs.unpublish(lab.id, note), "Lab unpublished")}>Unpublish</Button>}
          {(isAdmin || EDITABLE.has(s)) && <Button variant="ghost" disabled={busy} onClick={() => act(() => manageLabs.archive(lab.id), "Lab archived", onArchived)}><Trash2 size={14} aria-hidden="true" /> Archive</Button>}
        </div>
        {lab.approvals.length > 0 && (
          <ul className="ca-cm-history">
            {lab.approvals.map((a, i) => <li key={i}><strong>{a.action}</strong> by {a.actor || "unknown"} · {timeAgo(a.created_at)}{a.note ? ` — “${a.note}”` : ""}</li>)}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}

const SESSION_COLUMNS = [
  { key: "user", header: "Learner" },
  { key: "started", header: "Started", render: (s) => timeAgo(s.started_at) },
  { key: "status", header: "Status", render: (s) => <Badge variant={SESSION_VARIANT[s.status]}>{SESSION_LABEL[s.status]}</Badge> },
];

function LabUsage({ lab }) {
  const { data, error } = useAsync(() => manageLabs.sessions(lab.id), [lab.id]);
  return (
    <Card>
      <CardHeader><CardTitle>Usage</CardTitle></CardHeader>
      <CardContent>
        <dl className="ca-cm-stats ca-lm-stats">
          <div><dt>Sessions</dt><dd>{lab.usage.sessions}</dd></div>
          <div><dt>Learners</dt><dd>{lab.usage.learners}</dd></div>
          <div><dt>Completed</dt><dd>{lab.usage.completed}</dd></div>
          <div><dt>Average score</dt><dd>{lab.usage.average_score == null ? "—" : `${lab.usage.average_score}%`}</dd></div>
        </dl>
        {error && <Alert variant="error">{error.message}</Alert>}
        {data && <Table rows={data} emptyMessage="Nobody has started this lab yet."
          columns={[...SESSION_COLUMNS, { key: "score", header: "Score", render: (s) => (s.score_percent == null ? "—" : `${s.score_percent}%`) }]} />}
      </CardContent>
    </Card>
  );
}

function RunningSessions() {
  const { data, error, reload } = useAsync(() => manageLabs.active(), []);
  const [failure, setFailure] = useState("");
  const [busy, setBusy] = useState(null);
  const stop = async (id) => {
    setBusy(id);
    setFailure("");
    try {
      await manageLabs.stopSession(id);
    } catch (err) {
      setFailure(err.message);
    }
    setBusy(null);
    reload();
  };
  return (
    <Card>
      <CardHeader><CardTitle>Running now</CardTitle><Button size="sm" variant="ghost" onClick={reload}>Refresh</Button></CardHeader>
      <CardContent>
        {(error || failure) && <Alert variant="error">{error?.message || failure}</Alert>}
        {data && <Table rows={data} emptyMessage="No lab is running."
          columns={[{ key: "lab", header: "Lab", render: (s) => s.lab.title }, ...SESSION_COLUMNS,
            { key: "stop", header: "", render: (s) => (ACTIVE_STATUSES.has(s.status) ? (
              <Button size="sm" variant="outline" disabled={busy === s.id} onClick={() => stop(s.id)} aria-label={`Stop the lab of ${s.user}`}>Stop</Button>
            ) : null) }]} />}
      </CardContent>
    </Card>
  );
}

function Editor({ id, isAdmin, onBack }) {
  const isNew = id === "new";
  const [, setParams] = useSearchParams();
  const options = useAsync(() => manageLabs.options(), []);
  const { data: lab, error, setData } = useAsync(() => (isNew ? Promise.resolve(null) : manageLabs.get(id)), [id]);
  if (error || options.error) return <Alert variant="error" title="Could not load the lab editor">{(error || options.error).message}</Alert>;
  if (!options.data || (!isNew && !lab)) return <Spinner label="Loading lab…" />;
  const locked = !!lab && !isAdmin && !EDITABLE.has(lab.status);
  return (
    <div className="ca-page-stack">
      <div><Button variant="ghost" size="sm" onClick={onBack}><ArrowLeft size={14} aria-hidden="true" /> All labs</Button></div>
      <div className="ca-cm-layout">
        <Card>
          <CardHeader><CardTitle>{isNew ? "New lab" : lab.title}</CardTitle></CardHeader>
          <CardContent>
            <LabForm key={lab?.updated_at || "new"} lab={lab} options={options.data} locked={locked}
              onSaved={(saved) => (isNew ? setParams({ edit: String(saved.id) }) : setData(saved))} />
          </CardContent>
        </Card>
        {lab && (
          <div className="ca-page-stack">
            <Workflow lab={lab} isAdmin={isAdmin} onChange={setData} onArchived={onBack} />
            <LabUsage lab={lab} />
          </div>
        )}
      </div>
    </div>
  );
}

export function LabManagement({ role }) {
  const isAdmin = role === "admin";
  const [params, setParams] = useSearchParams();
  const editing = params.get("edit");
  const { data, error, loading } = useAsync(() => (editing ? Promise.resolve(null) : manageLabs.list()), [editing]);
  const columns = [
    { key: "title", header: "Lab", render: (l) => <button type="button" className="ca-cm-link" onClick={() => setParams({ edit: String(l.id) })}>{l.title}</button> },
    { key: "category", header: "Category", render: (l) => l.category_label },
    { key: "status", header: "Status", render: (l) => <StatusBadge status={l.status} /> },
    { key: "tasks", header: "Tasks", render: (l) => l.task_count },
    { key: "usage", header: "Completed / sessions", render: (l) => `${l.usage.completed} / ${l.usage.sessions}` },
    ...(isAdmin ? [{ key: "author", header: "Author", render: (l) => l.author.name || "—" }] : []),
  ];
  return (
    <div className="ca-page-stack">
      <PageHeader eyebrow={isAdmin ? "Administration" : "Teaching"} title="Lab management"
        description={isAdmin ? "Review, publish and monitor virtual labs." : "Create labs from approved environments and submit them for review."}
        actions={!editing && <Button onClick={() => setParams({ edit: "new" })}><Plus size={16} aria-hidden="true" /> New lab</Button>} />
      {editing ? <Editor key={editing} id={editing} isAdmin={isAdmin} onBack={() => setParams({})} /> : (
        <>
          {error && <Alert variant="error">{error.message}</Alert>}
          {loading && !data && <Spinner label="Loading labs…" />}
          {data?.length === 0 && <EmptyState title="No labs yet">Labs start as drafts and are published after review.</EmptyState>}
          {data?.length > 0 && <Card><CardContent><Table columns={columns} rows={data} /></CardContent></Card>}
          {isAdmin && <RunningSessions />}
        </>
      )}
    </div>
  );
}
