/**
 * FILE: src/pages/shared/AnnouncementManagement.jsx
 *
 * PURPOSE:
 *   Write, publish and withdraw announcements (Phase 8). Admins choose any
 *   audience, instructors one of their own published courses (server rule).
 *   ?edit=new | <id> opens the form.
 *
 * GOOD TO KNOW:
 *   Publishing notifies the audience and cannot be repeated, so the button
 *   asks once more and saves the text first.
 */
import { useState } from "react";
import { useDispatch } from "react-redux";
import { useSearchParams } from "react-router-dom";
import { ArrowLeft, Plus } from "lucide-react";

import { Markdown } from "../../components/learning/Markdown";
import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge, Button, Card, CardContent, CardHeader, CardTitle, EmptyState, FormField, Input, Select, Spinner, Table, Textarea } from "../../components/ui";
import { useAsync } from "../../hooks/useAsync";
import { manageAnnouncements } from "../../services/gamificationService";
import { plural } from "../../services/manageService";
import { pushToast } from "../../store/slices/uiSlice";
import { fieldErrorsFromApi } from "../../utils/formErrors";
import { ConfirmButton } from "./course/ConfirmButton";
import "./ChallengeManagement.css";

const STATUS = { draft: ["Draft", "neutral"], published: ["Published", "success"], expired: ["Ended", "warning"], withdrawn: ["Withdrawn", "danger"] };
const Status = ({ value }) => <Badge variant={STATUS[value][1]}>{STATUS[value][0]}</Badge>;

/** ISO time -> value of <input type="datetime-local"> in the browser's own time zone. */
export function toLocalInput(iso) {
  if (!iso) return "";
  const date = new Date(iso);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

function Editor({ item, options, onClose }) {
  const dispatch = useDispatch();
  const [saved, setSaved] = useState(item);
  const [form, setForm] = useState({
    title: item?.title || "", body: item?.body || "", audience: item?.audience || options.audiences[0].key,
    course_id: item?.course_id ?? options.courses[0]?.id ?? "", expires_at: toLocalInput(item?.expires_at),
  });
  const [errors, setErrors] = useState({});
  const [problem, setProblem] = useState("");
  const [busy, setBusy] = useState(false);
  const [asking, setAsking] = useState(false);
  const set = (key) => (e) => { setForm((f) => ({ ...f, [key]: e.target.value })); setAsking(false); };
  const isDraft = !saved || saved.status === "draft";
  const locked = saved?.status === "withdrawn";
  const toCourse = form.audience === "course";

  const act = async (fn, message, close = false) => {
    setBusy(true);
    setErrors({});
    setProblem("");
    try {
      const result = await fn();
      dispatch(pushToast({ title: typeof message === "function" ? message(result) : message, variant: "success" }));
      if (close) onClose();
    } catch (err) {
      setErrors(fieldErrorsFromApi(err));
      setProblem(err.message);
    } finally {
      setBusy(false);
      setAsking(false);
    }
  };
  const save = async () => {
    const body = { title: form.title, body: form.body, expires_at: form.expires_at ? new Date(form.expires_at).toISOString() : null };
    if (isDraft) Object.assign(body, { audience: form.audience, course_id: toCourse ? Number(form.course_id) || null : null });
    const next = saved ? await manageAnnouncements.update(saved.id, body) : await manageAnnouncements.create(body);
    setSaved(next);
    return next;
  };
  const publish = async () => manageAnnouncements.publish((await save()).id);

  return (
    <>
      <div><Button variant="ghost" size="sm" onClick={onClose}><ArrowLeft size={14} aria-hidden="true" /> All announcements</Button></div>
      <div className="ca-cm-layout">
        <Card><CardContent>
          <form className="ca-cm-form" noValidate onSubmit={(e) => { e.preventDefault(); act(save, "Announcement saved"); }}>
            {problem && <Alert variant="error">{problem}</Alert>}
            <fieldset className="ca-cm-fieldset" disabled={busy || locked}>
              <FormField id="an-title" label="Title" required error={errors.title}><Input id="an-title" value={form.title} maxLength={140} onChange={set("title")} /></FormField>
              <FormField id="an-body" label="Text" required error={errors.body} hint="Markdown: **bold**, lists, [links](https://…)."><Textarea id="an-body" rows={8} value={form.body} maxLength={5000} onChange={set("body")} /></FormField>
              <div className="ca-cm-row">
                <FormField id="an-audience" label="Audience" error={errors.audience} hint={isDraft ? undefined : "Fixed after publishing."}>
                  <Select id="an-audience" value={form.audience} disabled={!isDraft} onChange={set("audience")}>{options.audiences.map((a) => <option key={a.key} value={a.key}>{a.label}</option>)}</Select>
                </FormField>
                {toCourse && (
                  <FormField id="an-course" label="Course" error={errors.course_id} hint={options.courses.length ? undefined : "You need a published course first."}>
                    <Select id="an-course" value={form.course_id} disabled={!isDraft} onChange={set("course_id")}>
                      {saved?.course_id && !options.courses.some((c) => c.id === saved.course_id) && <option value={saved.course_id}>{saved.audience_label}</option>}
                      {options.courses.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
                    </Select>
                  </FormField>
                )}
                <FormField id="an-expires" label="Show until (optional)" error={errors.expires_at}><Input id="an-expires" type="datetime-local" value={form.expires_at} onChange={set("expires_at")} /></FormField>
              </div>
            </fieldset>
            {!locked && (
              <div className="ca-cm-actions">
                <Button type="submit" variant={isDraft ? "outline" : "primary"} disabled={busy}>{isDraft ? "Save draft" : "Save changes"}</Button>
                {isDraft && (asking
                  ? <Button disabled={busy} onClick={() => act(publish, (r) => `Published. ${plural(r.notified, "notification")} sent.`, true)}>Really publish and notify?</Button>
                  : <Button disabled={busy} onClick={() => setAsking(true)}>Publish</Button>)}
                {saved?.status === "draft" && <ConfirmButton label="Delete draft" disabled={busy} onConfirm={() => act(() => manageAnnouncements.remove(saved.id), "Draft deleted", true)}>Delete</ConfirmButton>}
                {!isDraft && <ConfirmButton label="Withdraw announcement" confirmLabel="Really withdraw?" disabled={busy} onConfirm={() => act(() => manageAnnouncements.withdraw(saved.id), "Announcement withdrawn", true)}>Withdraw</ConfirmButton>}
              </div>
            )}
          </form>
        </CardContent></Card>
        <Card>
          <CardHeader><CardTitle>Preview</CardTitle></CardHeader>
          <CardContent><strong>{form.title || "Title"}</strong><Markdown>{form.body || "Text"}</Markdown></CardContent>
        </Card>
      </div>
    </>
  );
}

export function AnnouncementManagement({ role }) {
  const isAdmin = role === "admin";
  const [params, setParams] = useSearchParams();
  const editing = params.get("edit");
  const { data, error, reload } = useAsync(() => manageAnnouncements.list(), []);
  const item = data?.announcements.find((a) => String(a.id) === editing);
  const close = () => { setParams({}); reload(); };
  return (
    <div className="ca-page-stack">
      <PageHeader eyebrow={isAdmin ? "Governance" : "Teaching"} title="Announcements"
        description={isAdmin ? "Write to everyone, to one role or to the learners of a course." : "Write to the learners of your own courses."}
        actions={!editing && <Button onClick={() => setParams({ edit: "new" })}><Plus size={16} aria-hidden="true" /> New announcement</Button>} />
      {error && <Alert variant="error">{error.message}</Alert>}
      {!data && !error && <Spinner label="Loading announcements…" />}
      {data && editing && (item || editing === "new"
        ? <Editor key={editing} item={item} options={data} onClose={close} />
        : <EmptyState title="Announcement not found" action={<Button onClick={close}>All announcements</Button>} />)}
      {data && !editing && (data.announcements.length === 0
        ? <EmptyState title="No announcements yet">A draft is only visible to you and administrators until you publish it.</EmptyState>
        : (
          <Card><CardContent><Table rows={data.announcements} columns={[
            { key: "title", header: "Title", render: (a) => <button type="button" className="ca-cm-link" onClick={() => setParams({ edit: String(a.id) })}>{a.title}</button> },
            { key: "audience", header: "Audience", render: (a) => a.audience_label },
            { key: "status", header: "Status", render: (a) => <Status value={a.status} /> },
            { key: "published_at", header: "Published", render: (a) => (a.published_at ? new Date(a.published_at).toLocaleDateString() : "—") },
            { key: "author", header: "Author", render: (a) => a.author || "—" },
          ]} /></CardContent></Card>
        ))}
    </div>
  );
}
