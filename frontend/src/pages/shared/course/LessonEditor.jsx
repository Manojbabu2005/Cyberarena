/**
 * FILE: src/pages/shared/course/LessonEditor.jsx
 *
 * PURPOSE:
 *   Write one lesson: title, Markdown text with preview, video, files and
 *   links, and the quiz (Phase 7).
 *
 * GOOD TO KNOW:
 *   * Text is saved with "Save lesson". Files, links and the quiz are saved on
 *     their own, so the text you are typing is never replaced by them.
 *   * The preview uses the same Markdown component as the student page.
 *   * Uploaded images can be put into the text with "Insert".
 */
import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, Eye, FileUp } from "lucide-react";

import { Markdown } from "../../../components/learning/Markdown";
import { Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle, FormField, Input, Textarea } from "../../../components/ui";
import { manageCourses } from "../../../services/manageService";
import { fieldErrorsFromApi, firstMessage } from "../../../utils/formErrors";
import { ConfirmButton } from "./ConfirmButton";
import { QuizBuilder } from "./QuizBuilder";

const TYPE_LABEL = { link: "Link", download: "File", image: "Image" };

function Resources({ lesson, locked, onReload, onInsert }) {
  const [link, setLink] = useState({ title: "", url: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const fileInput = useRef(null);
  const run = async (fn) => {
    setBusy(true);
    setError("");
    try {
      await fn();
      await onReload();
      return true;
    } catch (err) {
      setError(firstMessage(err.details) || err.message);
      return false;
    } finally {
      setBusy(false);
    }
  };
  const upload = async (e) => {
    const file = e.target.files?.[0];
    if (file) await run(() => manageCourses.uploadFile(lesson.id, file));
    if (fileInput.current) fileInput.current.value = ""; // the same file can be chosen again
  };
  const addLink = async (e) => {
    e.preventDefault();
    if (await run(() => manageCourses.addLink(lesson.id, { title: link.title.trim(), url: link.url.trim() }))) setLink({ title: "", url: "" });
  };
  return (
    <Card>
      <CardHeader><CardTitle>Files and links</CardTitle></CardHeader>
      <CardContent>
        {error && <Alert variant="error">{error}</Alert>}
        {lesson.resources.length === 0 && <p className="ca-cm-muted">Nothing attached yet.</p>}
        <ul className="ca-co-resources">
          {lesson.resources.map((r) => (
            <li key={r.id}>
              <Badge variant="neutral">{TYPE_LABEL[r.resource_type]}</Badge>
              <a href={r.url} target="_blank" rel="noopener noreferrer">{r.title}</a>
              {!locked && (
                <span className="ca-co-tools">
                  {r.resource_type === "image" && <Button size="sm" variant="outline" aria-label={`Insert ${r.title} into the text`} onClick={() => onInsert(r)}>Insert</Button>}
                  <ConfirmButton label={`Delete ${r.title}`} disabled={busy} onConfirm={() => run(() => manageCourses.removeResource(r.id))} />
                </span>
              )}
            </li>
          ))}
        </ul>
        {!locked && (
          <>
            <input ref={fileInput} type="file" hidden aria-label="Upload a file" onChange={upload}
              accept=".png,.jpg,.jpeg,.webp,.pdf,.pcap,.pcapng,.txt,.log,.csv,.md,.conf" />
            <Button variant="outline" size="sm" disabled={busy} onClick={() => fileInput.current?.click()}><FileUp size={14} aria-hidden="true" /> Upload file</Button>
            <p className="ca-cm-muted ca-co-hint">Image, PDF, PCAP or text, up to 5 MB. Anyone with the address of a file can open it, so upload nothing confidential.</p>
            <form className="ca-co-link" onSubmit={addLink}>
              <Input aria-label="Link title" placeholder="Link title" value={link.title} maxLength={160} onChange={(e) => setLink((l) => ({ ...l, title: e.target.value }))} />
              <Input aria-label="Link address" placeholder="https://…" value={link.url} maxLength={500} onChange={(e) => setLink((l) => ({ ...l, url: e.target.value }))} />
              <Button type="submit" size="sm" variant="outline" disabled={busy || !link.title.trim() || !link.url.trim()}>Add link</Button>
            </form>
          </>
        )}
      </CardContent>
    </Card>
  );
}

export function LessonEditor({ course, lesson, locked, onChange, onReload, onDirty, onBack }) {
  const [form, setForm] = useState({
    title: lesson.title, content: lesson.content, video_url: lesson.video_url || "", estimated_minutes: lesson.estimated_minutes,
  });
  const [errors, setErrors] = useState({});
  const [state, setState] = useState("idle"); // idle | saving | saved
  const [preview, setPreview] = useState(false);
  const textarea = useRef(null);
  const set = (field) => (e) => { onDirty("lesson", true); setState("idle"); setForm((f) => ({ ...f, [field]: e.target.value })); };

  const save = async (e) => {
    e.preventDefault();
    setState("saving");
    setErrors({});
    try {
      onChange(await manageCourses.updateLesson(lesson.id, {
        title: form.title.trim(), content: form.content, video_url: form.video_url.trim() || null, estimated_minutes: Number(form.estimated_minutes) || 0,
      }));
      onDirty("lesson", false);
      setState("saved");
    } catch (err) {
      setErrors({ ...fieldErrorsFromApi(err), _form: err.message });
      setState("idle");
    }
  };
  const insertImage = (r) => {
    const at = textarea.current?.selectionStart ?? form.content.length;
    const alt = r.title.replace(/[[\]\\]/g, "");
    onDirty("lesson", true);
    setState("idle");
    setForm((f) => ({ ...f, content: `${f.content.slice(0, at)}![${alt}](${r.url})${f.content.slice(at)}` }));
  };

  return (
    <div className="ca-page-stack">
      <div className="ca-co-lesson-bar">
        <Button variant="ghost" size="sm" onClick={onBack}><ArrowLeft size={14} aria-hidden="true" /> All lessons</Button>
        <Link to={`/app/student/learn/${course.slug}/lessons/${lesson.id}`} target="_blank" className="ca-co-preview-link">
          <Eye size={14} aria-hidden="true" /> View saved lesson as a student
        </Link>
      </div>
      <Card>
        <CardContent>
          <form onSubmit={save} className="ca-cm-form" noValidate>
            {errors._form && <Alert variant="error">{errors._form}</Alert>}
            <fieldset disabled={locked || state === "saving"} className="ca-cm-fieldset">
              <FormField id="le-title" label="Lesson title" required error={errors.title}>
                <Input id="le-title" value={form.title} onChange={set("title")} maxLength={160} hasError={!!errors.title} />
              </FormField>
              <div className="ca-co-two">
                <FormField id="le-video" label="Video" hint="YouTube or Vimeo address (optional)" error={errors.video_url}>
                  <Input id="le-video" value={form.video_url} onChange={set("video_url")} maxLength={500} hasError={!!errors.video_url} />
                </FormField>
                <FormField id="le-minutes" label="Minutes" error={errors.estimated_minutes}>
                  <Input id="le-minutes" type="number" min={0} max={1000} value={form.estimated_minutes} onChange={set("estimated_minutes")} />
                </FormField>
              </div>
            </fieldset>
            <div className="ca-co-lesson-bar">
              <strong id="le-content-label">Text</strong>
              <Button size="sm" variant="outline" aria-pressed={preview} onClick={() => setPreview((p) => !p)}>{preview ? "Edit text" : "Preview"}</Button>
            </div>
            {preview ? <div className="ca-co-preview"><Markdown>{form.content || "*Nothing written yet.*"}</Markdown></div> : (
              <FormField id="le-content" error={errors.content} hint="Markdown: # heading, **bold**, - list, ``` code block.">
                <Textarea id="le-content" aria-labelledby="le-content-label" rows={18} value={form.content} onChange={set("content")}
                  disabled={locked || state === "saving"} className="ca-cm-mono" onSelect={(e) => { textarea.current = e.target; }} />
              </FormField>
            )}
            {!locked && (
              <div className="ca-co-lesson-bar">
                <Button type="submit" disabled={state === "saving"}>{state === "saving" ? "Saving…" : "Save lesson"}</Button>
                <span role="status" className="ca-cm-muted">{state === "saved" ? "Saved." : ""}</span>
              </div>
            )}
          </form>
        </CardContent>
      </Card>
      <Resources lesson={lesson} locked={locked} onReload={onReload} onInsert={insertImage} />
      <QuizBuilder lesson={lesson} locked={locked} onReload={onReload} onDirty={(d) => onDirty("quiz", d)} />
    </div>
  );
}
