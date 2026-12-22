/**
 * FILE: src/pages/student/CtfChallenges.jsx
 *
 * PURPOSE:
 *   Page 16 — CTF Challenges (Phase 5). Lists published challenges with
 *   category, difficulty, points, solve counts and the learner's own status;
 *   filters by category / difficulty / solved state / search; and shows the
 *   learner's submission history. Everything comes from /api/v1/ctf.
 *
 * CONNECTIONS:
 *   services/ctfService.js, pages/student/ChallengeDetail.jsx (each card links
 *   there), pages/student/Leaderboard.jsx.
 */
import { useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, Flag, Lightbulb, Search, Trophy, Users } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge, Button, EmptyState, Input, Select, Spinner, StatCard, Table } from "../../components/ui";
import { ctf, DIFFICULTY_VARIANT } from "../../services/ctfService";
import { DIFFICULTIES } from "../../services/learningService";
import { timeAgo } from "../../services/accountService";
import { useAsync } from "../../hooks/useAsync";
import "./Ctf.css";

export function ChallengeCard({ challenge }) {
  return (
    <article className={`ca-ctf-card${challenge.solved ? " ca-ctf-card--solved" : ""}`}>
      <div className="ca-ctf-card__top">
        <h3 className="ca-ctf-card__title">
          <Link to={`/app/student/ctf/${challenge.slug}`}>{challenge.title}</Link>
        </h3>
        <span className="ca-ctf-card__points">{challenge.points} pts</span>
      </div>
      {challenge.summary && <p className="ca-ctf-card__summary">{challenge.summary}</p>}
      <div className="ca-ctf-card__meta">
        <Badge variant="blue">{challenge.category_label}</Badge>
        <Badge variant={DIFFICULTY_VARIANT[challenge.difficulty] || "neutral"}>{challenge.difficulty}</Badge>
        <span className="ca-ctf-card__meta-item"><Users size={14} aria-hidden="true" /> {challenge.solves} solved</span>
        {challenge.hint_count > 0 && (
          <span className="ca-ctf-card__meta-item"><Lightbulb size={14} aria-hidden="true" /> {challenge.hint_count} hints</span>
        )}
        {challenge.solved ? (
          <Badge variant="success"><CheckCircle2 size={12} aria-hidden="true" /> Solved</Badge>
        ) : challenge.attempts > 0 ? (
          <span>{challenge.attempts} attempt{challenge.attempts === 1 ? "" : "s"}</span>
        ) : null}
      </div>
    </article>
  );
}

function ChallengeBrowser() {
  const [filters, setFilters] = useState({ category: "", difficulty: "", status: "", search: "" });
  const params = Object.fromEntries(Object.entries(filters).filter(([, v]) => v));
  const { data, error, loading } = useAsync(() => ctf.challenges(params), [JSON.stringify(params)]);
  const set = (field) => (e) => setFilters((f) => ({ ...f, [field]: e.target.value }));
  const summary = data?.summary;

  return (
    <>
      {summary && (
        <div className="ca-ctf-summary">
          <StatCard label="Your points" value={summary.points} icon={Trophy}
            caption={summary.can_score ? "Earned from solved challenges" : "Staff accounts do not earn points"} />
          <StatCard label="Solved" value={`${summary.solved} / ${summary.total_challenges}`} icon={Flag}
            caption="Published challenges" />
          <StatCard label="All-time rank" value={summary.rank ? `#${summary.rank}` : "—"} icon={Users}
            caption={summary.rank ? <Link to="/app/student/leaderboard">View leaderboard</Link> : "Solve a challenge to be ranked"} />
        </div>
      )}

      {data && (
        <div className="ca-pill-tabs" role="group" aria-label="Category">
          <button type="button" aria-pressed={!filters.category}
            className={`ca-pill-tab${!filters.category ? " ca-pill-tab--active" : ""}`}
            onClick={() => setFilters((f) => ({ ...f, category: "" }))}>All</button>
          {data.categories.map((c) => (
            <button key={c.slug} type="button" aria-pressed={filters.category === c.slug}
              className={`ca-pill-tab${filters.category === c.slug ? " ca-pill-tab--active" : ""}`}
              onClick={() => setFilters((f) => ({ ...f, category: c.slug }))}>
              {c.label}<span className="ca-pill-tab__count">{c.solved}/{c.total}</span>
            </button>
          ))}
        </div>
      )}

      <div className="ca-filters">
        <label className="ca-filters__search">
          <Search size={16} aria-hidden="true" />
          <Input placeholder="Search challenges" value={filters.search} onChange={set("search")} aria-label="Search challenges" />
        </label>
        <Select value={filters.difficulty} onChange={set("difficulty")} aria-label="Difficulty">
          <option value="">Any difficulty</option>
          {DIFFICULTIES.map((d) => <option key={d} value={d}>{d}</option>)}
        </Select>
        <Select value={filters.status} onChange={set("status")} aria-label="Status">
          <option value="">Solved and unsolved</option>
          <option value="unsolved">Unsolved</option>
          <option value="solved">Solved</option>
        </Select>
      </div>

      {error && <Alert variant="error" title="Could not load challenges">{error.message}</Alert>}
      {loading && !data && <Spinner label="Loading challenges…" />}
      {data && data.challenges.length === 0 && (
        <EmptyState icon={Flag} title="No challenges found">
          {Object.keys(params).length ? "Try a different filter." : "No challenges have been published yet."}
        </EmptyState>
      )}
      {data && data.challenges.length > 0 && (
        <div className="ca-ctf-grid">
          {data.challenges.map((c) => <ChallengeCard key={c.id} challenge={c} />)}
        </div>
      )}
    </>
  );
}

function SubmissionHistory() {
  const [page, setPage] = useState(1);
  const { data, error, loading } = useAsync(() => ctf.submissions({ page, per_page: 20 }), [page]);
  const columns = [
    { key: "when", header: "When", render: (s) => <span title={s.created_at}>{timeAgo(s.created_at)}</span> },
    { key: "challenge", header: "Challenge", render: (s) => <Link to={`/app/student/ctf/${s.challenge.slug}`}>{s.challenge.title}</Link> },
    { key: "result", header: "Result", render: (s) => <Badge variant={s.correct ? "success" : "danger"}>{s.correct ? "Correct" : "Incorrect"}</Badge> },
    { key: "submitted", header: "Submitted", render: (s) => (s.submitted ? <code className="ca-mono-cell">{s.submitted}</code> : <span className="ca-muted">hidden (correct flag)</span>) },
    { key: "points", header: "Points", render: (s) => (s.points_awarded ? `+${s.points_awarded}` : "—") },
  ];
  if (error) return <Alert variant="error">{error.message}</Alert>;
  if (loading && !data) return <Spinner label="Loading history…" />;
  return (
    <>
      <Table columns={columns} rows={data.items} emptyMessage="You have not submitted any flags yet." />
      {data.pagination.pages > 1 && (
        <div className="ca-pager">
          <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</Button>
          <span>Page {data.pagination.page} of {data.pagination.pages}</span>
          <Button size="sm" variant="outline" disabled={page >= data.pagination.pages} onClick={() => setPage(page + 1)}>Next</Button>
        </div>
      )}
    </>
  );
}

export function CtfChallenges() {
  const [tab, setTab] = useState("challenges");
  return (
    <div className="ca-page-stack">
      <PageHeader
        eyebrow="CTF"
        title="CTF Challenges"
        description="Solve capture-the-flag puzzles, submit flags and earn points. Flags are checked on the server; each challenge scores once."
      />
      <div className="ca-pill-tabs" role="tablist" aria-label="CTF views">
        {[["challenges", "Challenges"], ["history", "My submissions"]].map(([value, label]) => (
          <button key={value} type="button" role="tab" aria-selected={tab === value}
            className={`ca-pill-tab${tab === value ? " ca-pill-tab--active" : ""}`} onClick={() => setTab(value)}>
            {label}
          </button>
        ))}
      </div>
      {tab === "challenges" ? <ChallengeBrowser /> : <SubmissionHistory />}
    </div>
  );
}
