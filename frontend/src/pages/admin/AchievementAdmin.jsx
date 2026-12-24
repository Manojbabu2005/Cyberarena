/**
 * FILE: src/pages/admin/AchievementAdmin.jsx
 *
 * PURPOSE:
 *   Admin page for badges and certificates (Phase 8).
 *     Badges        rule = "metric reaches number"; the metrics are fixed in the
 *                   backend because each one is counted from saved activity
 *     Certificates  search, revoke with a reason, restore
 *   There is no "give this badge to ..." button on purpose.
 */
import { useState } from "react";
import { useDispatch } from "react-redux";
import { useSearchParams } from "react-router-dom";
import { Link } from "react-router-dom";
import { ArrowLeft, Plus } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge, Button, Card, CardContent, FormField, Input, Select, Spinner, Table, Tabs, Textarea } from "../../components/ui";
import { useAsync } from "../../hooks/useAsync";
import { manageAchievements, manageCertificates } from "../../services/gamificationService";
import { plural } from "../../services/manageService";
import { pushToast } from "../../store/slices/uiSlice";
import { fieldErrorsFromApi } from "../../utils/formErrors";
import { ConfirmButton } from "../shared/course/ConfirmButton";
import "../../components/analytics/CourseInsights.css";
import "../shared/ChallengeManagement.css";

const BLANK = { title: "", description: "", category: "learning", metric: "lessons_completed", threshold: 1, points: 10, is_active: true };

function BadgeForm({ item, options, onDone }) {
  const dispatch = useDispatch();
  const [form, setForm] = useState(() => Object.fromEntries(Object.keys(BLANK).map((k) => [k, (item || BLANK)[k]])));
  const [errors, setErrors] = useState({});
  const [problem, setProblem] = useState("");
  const [busy, setBusy] = useState(false);
  const fixed = (item?.earned_by || 0) > 0;
  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.type === "checkbox" ? e.target.checked : e.target.value }));
  const run = async (fn, title) => {
    setBusy(true);
    setErrors({});
    setProblem("");
    try {
      await fn();
      dispatch(pushToast({ title, variant: "success" }));
      onDone();
    } catch (err) {
      setErrors(fieldErrorsFromApi(err));
      setProblem(err.message);
      setBusy(false);
    }
  };
  const save = (e) => {
    e.preventDefault();
    const body = { ...form, threshold: Number(form.threshold), points: Number(form.points) };
    run(() => (item ? manageAchievements.update(item.id, body) : manageAchievements.create(body)), "Achievement saved");
  };
  return (
    <>
      <div><Button variant="ghost" size="sm" onClick={onDone}><ArrowLeft size={14} aria-hidden="true" /> All badges</Button></div>
      <Card><CardContent>
        <form className="ca-cm-form" onSubmit={save} noValidate>
          {problem && <Alert variant="error">{problem}</Alert>}
          {fixed && <Alert variant="info">{plural(item.earned_by, "learner")} already earned this badge, so its rule and points are fixed.</Alert>}
          <FormField id="ac-title" label="Title" required error={errors.title}><Input id="ac-title" value={form.title} maxLength={80} onChange={set("title")} /></FormField>
          <FormField id="ac-desc" label="Description" required error={errors.description} hint="Tell learners what they have to do."><Textarea id="ac-desc" rows={2} value={form.description} maxLength={300} onChange={set("description")} /></FormField>
          <div className="ca-cm-row">
            <FormField id="ac-category" label="Group" error={errors.category}><Select id="ac-category" value={form.category} onChange={set("category")}>{options.categories.map((c) => <option key={c.key} value={c.key}>{c.label}</option>)}</Select></FormField>
            <FormField id="ac-metric" label="What is counted" error={errors.metric}><Select id="ac-metric" value={form.metric} disabled={fixed} onChange={set("metric")}>{options.metrics.map((m) => <option key={m.key} value={m.key}>{m.label}</option>)}</Select></FormField>
            <FormField id="ac-threshold" label="Number to reach" error={errors.threshold}><Input id="ac-threshold" type="number" min={1} value={form.threshold} disabled={fixed} onChange={set("threshold")} /></FormField>
            <FormField id="ac-points" label="Bonus points" error={errors.points}><Input id="ac-points" type="number" min={0} max={1000} value={form.points} disabled={fixed} onChange={set("points")} /></FormField>
          </div>
          <label className="ca-cm-check"><input type="checkbox" checked={form.is_active} onChange={set("is_active")} /> Active: learners can earn it</label>
          <div className="ca-cm-actions">
            <Button type="submit" disabled={busy}>Save</Button>
            {item && !fixed && <ConfirmButton label={`Delete ${item.title}`} disabled={busy} onConfirm={() => run(() => manageAchievements.remove(item.id), "Achievement deleted")}>Delete</ConfirmButton>}
          </div>
        </form>
      </CardContent></Card>
    </>
  );
}

function BadgeAdmin({ editing, onEdit }) {
  const { data, error, reload } = useAsync(() => manageAchievements.list(), []);
  if (error) return <Alert variant="error">{error.message}</Alert>;
  if (!data) return <Spinner label="Loading badges…" />;
  if (editing) {
    const item = data.achievements.find((a) => String(a.id) === editing);
    return <BadgeForm key={editing} item={item} options={data} onDone={() => { onEdit(null); reload(); }} />;
  }
  return (
    <Card><CardContent>
      <Table rows={data.achievements} emptyMessage="No badges yet. Run “flask seed-achievements” for the default set, or create one." columns={[
        { key: "title", header: "Badge", render: (a) => <button type="button" className="ca-cm-link" onClick={() => onEdit(String(a.id))}>{a.title}</button> },
        { key: "rule", header: "Rule", render: (a) => `${a.metric_label}: ${a.threshold}` },
        { key: "points", header: "Points" },
        { key: "earned_by", header: "Earned by" },
        { key: "is_active", header: "Status", render: (a) => (a.is_active ? <Badge variant="success">Active</Badge> : <Badge>Off</Badge>) },
      ]} />
    </CardContent></Card>
  );
}

function CertificateAdmin() {
  const dispatch = useDispatch();
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState({ search: "", page: 1 });
  const [revoking, setRevoking] = useState(null);
  const [reason, setReason] = useState("");
  const [problem, setProblem] = useState("");
  const { data, error, reload } = useAsync(() => manageCertificates.list({ ...query, per_page: 20 }), [query]);
  const run = async (fn, title) => {
    setProblem("");
    try {
      await fn();
      dispatch(pushToast({ title, variant: "success" }));
      setRevoking(null);
      setReason("");
      reload();
    } catch (err) {
      setProblem(err.message);
    }
  };
  const pages = data?.pagination;
  return (
    <Card><CardContent>
      {(error || problem) && <Alert variant="error">{problem || error.message}</Alert>}
      <form className="ca-insight-filters" onSubmit={(e) => { e.preventDefault(); setQuery({ search, page: 1 }); }}>
        <Input aria-label="Search certificates" placeholder="Name, course or code" value={search} maxLength={100} onChange={(e) => setSearch(e.target.value)} />
        <Button type="submit" variant="outline">Search</Button>
      </form>
      {revoking && (
        <form className="ca-cm-form" onSubmit={(e) => { e.preventDefault(); run(() => manageCertificates.revoke(revoking.id, reason), "Certificate revoked"); }}>
          <FormField id="ce-reason" label={`Why revoke the certificate of ${revoking.learner_name}?`} hint="The learner sees this reason. The public page only says “revoked”.">
            <Input id="ce-reason" autoFocus value={reason} maxLength={300} onChange={(e) => setReason(e.target.value)} />
          </FormField>
          <div className="ca-cm-actions">
            <Button type="submit" variant="danger" disabled={!reason.trim()}>Revoke certificate</Button>
            <Button variant="ghost" onClick={() => setRevoking(null)}>Cancel</Button>
          </div>
        </form>
      )}
      {!data && !error && <Spinner label="Loading certificates…" />}
      {data && <Table rows={data.items} emptyMessage="No certificates found." columns={[
        { key: "learner_name", header: "Learner" }, { key: "course_title", header: "Course" },
        { key: "code", header: "Code", render: (c) => <Link to={`/certificates/${c.code}`}>{c.code}</Link> },
        { key: "issued_at", header: "Issued", render: (c) => new Date(c.issued_at).toLocaleDateString() },
        { key: "valid", header: "Status", render: (c) => (c.valid ? <Badge variant="success">Valid</Badge> : <Badge variant="danger">Revoked</Badge>) },
        { key: "action", header: "", render: (c) => (c.valid
          ? <Button size="sm" variant="ghost" aria-label={`Revoke ${c.code}`} onClick={() => setRevoking(c)}>Revoke</Button>
          : <Button size="sm" variant="ghost" aria-label={`Restore ${c.code}`} onClick={() => run(() => manageCertificates.restore(c.id), "Certificate restored")}>Restore</Button>) },
      ]} />}
      {pages?.pages > 1 && (
        <div className="ca-insight-pager">
          <Button size="sm" variant="outline" disabled={pages.page <= 1} onClick={() => setQuery((q) => ({ ...q, page: q.page - 1 }))}>Previous</Button>
          <span>Page {pages.page} of {pages.pages}</span>
          <Button size="sm" variant="outline" disabled={pages.page >= pages.pages} onClick={() => setQuery((q) => ({ ...q, page: q.page + 1 }))}>Next</Button>
        </div>
      )}
    </CardContent></Card>
  );
}

export function AchievementAdmin() {
  const [params, setParams] = useSearchParams();
  const tab = params.get("tab") === "certificates" ? "certificates" : "badges";
  const editing = tab === "badges" ? params.get("edit") : null;
  return (
    <div className="ca-page-stack">
      <PageHeader eyebrow="Governance" title="Achievements and certificates" description="Badges are awarded by the system when a learner reaches the number. Certificates are issued when a course is completed."
        actions={tab === "badges" && !editing && <Button onClick={() => setParams({ edit: "new" })}><Plus size={16} aria-hidden="true" /> New badge</Button>} />
      <Tabs label="Achievements and certificates" items={[["badges", "Badges"], ["certificates", "Certificates"]]} value={tab} onChange={(t) => setParams({ tab: t })} />
      {tab === "badges" ? <BadgeAdmin editing={editing} onEdit={(id) => setParams(id ? { edit: id } : {})} /> : <CertificateAdmin />}
    </div>
  );
}
