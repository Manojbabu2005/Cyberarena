/**
 * FILE: src/pages/student/PracticeLabs.jsx
 *
 * PURPOSE:
 *   Page 15 — Practice Labs (Phase 6): catalogue with search, category,
 *   difficulty and own status, plus a banner for the lab that is open now.
 *
 * CONNECTIONS: services/labService.js; cards link to LabDetails.jsx.
 */
import { useState } from "react";
import { Link } from "react-router-dom";
import { Boxes, Clock, ListChecks, Lock, Search, Server } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge, EmptyState, Input, Select, Spinner } from "../../components/ui";
import { DIFFICULTY_VARIANT } from "../../services/ctfService";
import { labs, MY_STATUS } from "../../services/labService";
import { DIFFICULTIES } from "../../services/learningService";
import { useAsync } from "../../hooks/useAsync";
import "./Ctf.css";
import "./Labs.css";

export function ActiveLabBanner({ session }) {
  if (!session) return null;
  return (
    <Alert variant="info" title={`Lab open: ${session.lab.title}`}>
      You can run one lab at a time. <Link to={`/app/labs/${session.lab.slug}/workspace`}>Return to the workspace</Link>
    </Alert>
  );
}

function LabCard({ lab }) {
  const [label, variant] = MY_STATUS[lab.my_status];
  return (
    <article className="ca-ctf-card">
      <div className="ca-ctf-card__top">
        <h3 className="ca-ctf-card__title"><Link to={`/app/labs/${lab.slug}`}>{lab.title}</Link></h3>
        <span className="ca-ctf-card__points">{lab.points} pts</span>
      </div>
      <p className="ca-ctf-card__summary">{lab.summary}</p>
      <div className="ca-ctf-card__meta">
        <Badge variant="blue">{lab.category_label}</Badge>
        <Badge variant={DIFFICULTY_VARIANT[lab.difficulty] || "neutral"}>{lab.difficulty}</Badge>
        <Badge variant={variant}>{label}{lab.my_best_score != null ? ` · ${lab.my_best_score}%` : ""}</Badge>
        <span className="ca-ctf-card__meta-item"><Clock size={14} aria-hidden="true" /> {lab.estimated_minutes} min</span>
        <span className="ca-ctf-card__meta-item"><ListChecks size={14} aria-hidden="true" /> {lab.task_count} tasks</span>
        <span className="ca-ctf-card__meta-item"><Server size={14} aria-hidden="true" /> {lab.machine_count} {lab.machine_count === 1 ? "machine" : "machines"}</span>
        {!lab.access.allowed && <span className="ca-ctf-card__meta-item"><Lock size={14} aria-hidden="true" /> Enrolment needed</span>}
      </div>
    </article>
  );
}

export function PracticeLabs() {
  const [filters, setFilters] = useState({ search: "", category: "", difficulty: "", status: "" });
  const params = Object.fromEntries(Object.entries(filters).filter(([, v]) => v));
  const { data, error, loading } = useAsync(() => labs.list(params), [JSON.stringify(params)]);
  const set = (field) => (e) => setFilters((f) => ({ ...f, [field]: e.target.value }));

  return (
    <div className="ca-page-stack">
      <PageHeader eyebrow="Virtual labs" title="Practice Labs"
        description="Hands-on exercises in your own temporary Linux machine. Each lab is private to you and is deleted when you finish." />
      <ActiveLabBanner session={data?.active_session} />
      <div className="ca-filters">
        <label className="ca-filters__search">
          <Search size={16} aria-hidden="true" />
          <Input placeholder="Search labs" value={filters.search} onChange={set("search")} aria-label="Search labs" />
        </label>
        <Select value={filters.category} onChange={set("category")} aria-label="Category">
          <option value="">All categories</option>
          {(data?.categories || []).map((c) => <option key={c.slug} value={c.slug}>{c.label}</option>)}
        </Select>
        <Select value={filters.difficulty} onChange={set("difficulty")} aria-label="Difficulty">
          <option value="">Any difficulty</option>
          {DIFFICULTIES.map((d) => <option key={d} value={d}>{d}</option>)}
        </Select>
        <Select value={filters.status} onChange={set("status")} aria-label="Status">
          <option value="">Any status</option>
          {Object.entries(MY_STATUS).map(([value, [label]]) => <option key={value} value={value}>{label}</option>)}
        </Select>
      </div>
      {error && <Alert variant="error" title="Could not load labs">{error.message}</Alert>}
      {loading && !data && <Spinner label="Loading labs…" />}
      {data && data.labs.length === 0 && (
        <EmptyState icon={Boxes} title="No labs found">
          {Object.keys(params).length ? "Try a different filter." : "No labs have been published yet."}
        </EmptyState>
      )}
      {data && data.labs.length > 0 && <div className="ca-ctf-grid">{data.labs.map((l) => <LabCard key={l.id} lab={l} />)}</div>}
    </div>
  );
}
