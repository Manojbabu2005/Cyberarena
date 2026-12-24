/**
 * FILE: src/pages/shared/course/Curriculum.jsx
 *
 * PURPOSE:
 *   Modules and lessons of a course: add, rename, delete and change the order
 *   (Phase 7). Arrow buttons instead of dragging, so it also works with a
 *   keyboard and on a phone. A lesson moved past the edge of its module
 *   continues in the next one.
 */
import { useState } from "react";
import { ArrowDown, ArrowUp, Plus } from "lucide-react";

import { Alert, Badge, Button, Card, CardContent, EmptyState, Input } from "../../../components/ui";
import { formatMinutes } from "../../../services/learningService";
import { manageCourses } from "../../../services/manageService";
import { ConfirmButton } from "./ConfirmButton";
import { moveLesson, moveModule, toStructure } from "./structure";

function AddForm({ label, placeholder, busy, onAdd }) {
  const [title, setTitle] = useState("");
  const submit = async (e) => {
    e.preventDefault();
    if (title.trim() && (await onAdd(title.trim()))) setTitle("");
  };
  return (
    <form className="ca-co-add" onSubmit={submit}>
      <Input aria-label={placeholder} placeholder={placeholder} value={title} maxLength={160} onChange={(e) => setTitle(e.target.value)} />
      <Button type="submit" size="sm" variant="outline" disabled={busy || !title.trim()}><Plus size={14} aria-hidden="true" /> {label}</Button>
    </form>
  );
}

function ModuleTitle({ module, locked, onRename }) {
  const [title, setTitle] = useState(module.title);
  if (locked) return <h3 className="ca-co-module__title">{module.title}</h3>;
  const changed = title.trim() && title.trim() !== module.title;
  return (
    <form className="ca-co-add ca-co-module__name" onSubmit={(e) => { e.preventDefault(); if (changed) onRename(title.trim()); }}>
      <Input aria-label={`Name of module ${module.title}`} value={title} maxLength={160} onChange={(e) => setTitle(e.target.value)} />
      {changed && <Button type="submit" size="sm">Rename</Button>}
    </form>
  );
}

export function Curriculum({ course, locked, onChange, onReload, onOpenLesson }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const structure = toStructure(course.modules);

  const run = async (fn) => {
    setBusy(true);
    setError("");
    try {
      const updated = await fn();
      if (updated?.modules) onChange(updated);
      else await onReload();
      return true;
    } catch (err) {
      setError(err.message);
      return false;
    } finally {
      setBusy(false);
    }
  };
  const arrows = (title, move) => !locked && [[-1, ArrowUp, "up"], [1, ArrowDown, "down"]].map(([step, Icon, word]) => {
    const next = move(step);
    return (
      <Button key={word} size="sm" variant="ghost" disabled={busy || !next} aria-label={`Move ${title} ${word}`}
        onClick={() => run(() => manageCourses.setStructure(course.id, next))}><Icon size={14} aria-hidden="true" /></Button>
    );
  });

  return (
    <div className="ca-page-stack">
      {error && <Alert variant="error">{error}</Alert>}
      {course.modules.length === 0 && <EmptyState title="No modules yet">A module groups lessons, for example “Week 1” or “Permissions”.</EmptyState>}
      {course.modules.map((m) => (
        <Card key={m.id}>
          <CardContent>
            <div className="ca-co-module">
              <ModuleTitle key={m.title} module={m} locked={locked} onRename={(title) => run(() => manageCourses.updateModule(m.id, { title }))} />
              <div className="ca-co-tools">
                {arrows(`module ${m.title}`, (step) => moveModule(structure, m.id, step))}
                {!locked && (
                  <ConfirmButton label={`Delete module ${m.title}`} disabled={busy} confirmLabel={m.lessons.length ? "Delete with lessons?" : "Really delete?"}
                    onConfirm={() => run(() => manageCourses.removeModule(m.id))} />
                )}
              </div>
            </div>
            <ol className="ca-co-lessons">
              {m.lessons.map((l) => (
                <li key={l.id}>
                  <button type="button" className="ca-cm-link" onClick={() => onOpenLesson(l.id)}>{l.title}</button>
                  <span className="ca-co-lessons__meta">
                    {formatMinutes(l.estimated_minutes)}
                    {!l.content.trim() && !l.video_url && <Badge variant="warning">Empty</Badge>}
                    {l.quiz && <Badge variant="blue">Quiz</Badge>}
                  </span>
                  <span className="ca-co-tools">
                    {arrows(`lesson ${l.title}`, (step) => moveLesson(structure, l.id, step))}
                    {!locked && <ConfirmButton label={`Delete lesson ${l.title}`} disabled={busy} onConfirm={() => run(() => manageCourses.removeLesson(l.id))} />}
                  </span>
                </li>
              ))}
            </ol>
            {!locked && (
              <AddForm label="Add lesson" placeholder={`New lesson in ${m.title}`} busy={busy}
                onAdd={(title) => run(async () => (await manageCourses.addLesson(m.id, title)).course)} />
            )}
          </CardContent>
        </Card>
      ))}
      {!locked && <AddForm label="Add module" placeholder="New module" busy={busy} onAdd={(title) => run(() => manageCourses.addModule(course.id, title))} />}
    </div>
  );
}
