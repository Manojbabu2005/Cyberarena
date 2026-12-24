/**
 * FILE: src/pages/admin/LearningPathAdmin.jsx
 *
 * PURPOSE:
 *   Learning paths: texts, ordered list of courses, publish / unpublish,
 *   archive (Phase 7). Administrators only.
 *
 * CONNECTIONS:
 *   services/manageService.js managePaths.*; shown by pages/admin/CourseManagement.jsx.
 */
import { useState } from "react";
import { ArrowDown, ArrowLeft, ArrowUp, Plus, X } from "lucide-react";

import { Alert, Button, Card, CardContent, CardHeader, CardTitle, EmptyState, FormField, Input, Select, Spinner, Table, Textarea } from "../../components/ui";
import { useAsync } from "../../hooks/useAsync";
import { DIFFICULTIES } from "../../services/learningService";
import { manageCourses, managePaths } from "../../services/manageService";
import { fieldErrorsFromApi } from "../../utils/formErrors";
import { StatusBadge } from "../shared/ChallengeManagement";
import { ConfirmButton } from "../shared/course/ConfirmButton";

function PathEditor({ path, categories, courses, onSaved, onBack }) {
  const [form, setForm] = useState({
    title: path?.title || "", summary: path?.summary || "", description: path?.description || "",
    difficulty: path?.difficulty || "beginner", category_id: path?.category_id ?? "",
  });
  const [chosen, setChosen] = useState(path?.courses || []);
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const set = (field) => (e) => { setMessage(""); setForm((f) => ({ ...f, [field]: e.target.value })); };
  const arrange = (next) => { setMessage(""); setChosen(next); };
  const move = (i, step) => arrange(chosen.map((c, n) => (n === i ? chosen[i + step] : n === i + step ? chosen[i] : c)));

  const run = async (fn, done) => {
    setBusy(true);
    setErrors({});
    setMessage("");
    try {
      const result = await fn();
      setMessage(done);
      onSaved(result);
    } catch (err) {
      setErrors({ ...fieldErrorsFromApi(err), _form: err.message });
    } finally {
      setBusy(false);
    }
  };
  const persist = async () => {
    const body = { ...form, title: form.title.trim(), category_id: form.category_id === "" ? null : Number(form.category_id) };
    const saved = path ? await managePaths.update(path.id, body) : await managePaths.create(body);
    return managePaths.setCourses(saved.id, chosen.map((c) => c.id));
  };
  const available = courses.filter((c) => !chosen.some((x) => x.id === c.id));

  return (
    <div className="ca-page-stack">
      <div><Button variant="ghost" size="sm" onClick={onBack}><ArrowLeft size={14} aria-hidden="true" /> All learning paths</Button></div>
      <Card>
        <CardHeader><CardTitle>{path ? path.title : "New learning path"}</CardTitle>{path && <StatusBadge status={path.status} />}</CardHeader>
        <CardContent>
          <form className="ca-cm-form" noValidate onSubmit={(e) => { e.preventDefault(); run(persist, "Saved."); }}>
            {errors._form && <Alert variant="error">{errors._form}</Alert>}
            <fieldset disabled={busy} className="ca-cm-fieldset">
              <FormField id="lp-title" label="Title" required error={errors.title}><Input id="lp-title" value={form.title} maxLength={160} onChange={set("title")} /></FormField>
              <FormField id="lp-summary" label="Summary" error={errors.summary}><Input id="lp-summary" value={form.summary} maxLength={300} onChange={set("summary")} /></FormField>
              <FormField id="lp-description" label="Description" hint="Markdown" error={errors.description}><Textarea id="lp-description" rows={4} value={form.description} onChange={set("description")} /></FormField>
              <div className="ca-cm-row">
                <FormField id="lp-difficulty" label="Difficulty"><Select id="lp-difficulty" value={form.difficulty} onChange={set("difficulty")}>{DIFFICULTIES.map((d) => <option key={d} value={d}>{d}</option>)}</Select></FormField>
                <FormField id="lp-category" label="Category">
                  <Select id="lp-category" value={form.category_id} onChange={set("category_id")}>
                    <option value="">No category</option>
                    {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                  </Select>
                </FormField>
              </div>
              <div>
                <span className="ca-field__label">Courses in order</span>
                {chosen.length === 0 && <p className="ca-cm-muted">No courses yet.</p>}
                <ol className="ca-co-lessons">
                  {chosen.map((c, i) => (
                    <li key={c.id}>
                      <span>{i + 1}. {c.title}</span> <StatusBadge status={c.status} />
                      <span className="ca-co-tools">
                        <Button size="sm" variant="ghost" aria-label={`Move ${c.title} up`} disabled={i === 0} onClick={() => move(i, -1)}><ArrowUp size={14} aria-hidden="true" /></Button>
                        <Button size="sm" variant="ghost" aria-label={`Move ${c.title} down`} disabled={i === chosen.length - 1} onClick={() => move(i, 1)}><ArrowDown size={14} aria-hidden="true" /></Button>
                        <Button size="sm" variant="ghost" aria-label={`Remove ${c.title}`} onClick={() => arrange(chosen.filter((x) => x.id !== c.id))}><X size={14} aria-hidden="true" /></Button>
                      </span>
                    </li>
                  ))}
                </ol>
                <Select aria-label="Add a course" value="" onChange={(e) => arrange([...chosen, courses.find((c) => c.id === Number(e.target.value))])}>
                  <option value="" disabled>Add a course…</option>
                  {available.map((c) => <option key={c.id} value={c.id}>{c.title}{c.status === "published" ? "" : " (not published)"}</option>)}
                </Select>
                <p className="ca-cm-muted ca-co-hint">Students see only the published courses of a path.</p>
              </div>
              <div className="ca-co-lesson-bar">
                <Button type="submit">{busy ? "Saving…" : path ? "Save path" : "Create path"}</Button>
                <span role="status" className="ca-cm-muted">{message}</span>
                {path && (path.status === "published"
                  ? <Button variant="outline" onClick={() => run(() => managePaths.setPublished(path.id, false), "Unpublished.")}>Unpublish</Button>
                  : <Button variant="outline" onClick={() => run(async () => { await persist(); return managePaths.setPublished(path.id, true); }, "Published.")}>Save and publish</Button>)}
                {path && <ConfirmButton label={`Archive ${path.title}`} confirmLabel="Really archive?" onConfirm={() => run(async () => { await managePaths.archive(path.id); return null; }, "")}>Archive</ConfirmButton>}
              </div>
            </fieldset>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}

export function LearningPathAdmin() {
  const [open, setOpen] = useState(null); // "new" or a path id
  const { data, error, reload } = useAsync(async () => {
    const [paths, options, courses] = await Promise.all([managePaths.list(), manageCourses.options(), manageCourses.list()]);
    return { paths, categories: options.categories, courses };
  }, []);
  if (error) return <Alert variant="error">{error.message}</Alert>;
  if (!data) return <Spinner label="Loading learning paths…" />;
  if (open) {
    const path = data.paths.find((p) => p.id === open);
    if (open !== "new" && !path) return <Spinner label="Loading learning path…" />;
    return (
      <PathEditor key={open} path={path} categories={data.categories} courses={data.courses} onBack={() => setOpen(null)}
        onSaved={async (saved) => { await reload(); setOpen(saved ? saved.id : null); }} />
    );
  }
  return (
    <>
      <div><Button onClick={() => setOpen("new")}><Plus size={16} aria-hidden="true" /> New learning path</Button></div>
      {data.paths.length === 0 ? <EmptyState title="No learning paths yet">A learning path leads students through several courses in order.</EmptyState> : (
        <Card><CardContent><Table rows={data.paths} columns={[
          { key: "title", header: "Learning path", render: (p) => <button type="button" className="ca-cm-link" onClick={() => setOpen(p.id)}>{p.title}</button> },
          { key: "status", header: "Status", render: (p) => <StatusBadge status={p.status} /> },
          { key: "courses", header: "Courses", render: (p) => p.courses.length },
          { key: "difficulty", header: "Difficulty" },
        ]} /></CardContent></Card>
      )}
    </>
  );
}
