/**
 * FILE: src/pages/student/Leaderboard.jsx
 *
 * PURPOSE:
 *   Page 17 — Leaderboard (Phase 5). All-time and weekly (last 7 days)
 *   rankings by points, with completed-challenge counts and the
 *   viewer's own rank. Data: GET /api/v1/ctf/leaderboard, built from the
 *   points_transactions ledger. Users who switched off "Show me on
 *   leaderboards" in Settings are not listed for others.
 *
 * CONNECTIONS:
 *   services/ctfService.js, pages/student/Settings.jsx (privacy toggle).
 */
import { useState } from "react";
import { Link } from "react-router-dom";
import { Trophy } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Alert, Avatar, Badge, Card, CardContent, EmptyState, Spinner, StatCard, Table } from "../../components/ui";
import { ctf } from "../../services/ctfService";
import { useAsync } from "../../hooks/useAsync";
import "./Ctf.css";

const PERIODS = [["all", "All time"], ["weekly", "This week"]];

export function Leaderboard() {
  const [period, setPeriod] = useState("all");
  const { data, error, loading } = useAsync(() => ctf.leaderboard(period), [period]);
  const me = data?.me;

  const columns = [
    { key: "rank", header: "Rank", render: (e) => <span className="ca-lb-rank">#{e.rank}</span> },
    {
      key: "name",
      header: "Learner",
      render: (e) => (
        <span className="ca-lb-name">
          <Avatar name={e.name} src={e.avatar_url} size={28} />
          {e.has_profile || e.is_me ? <Link className="ca-text-link" to={`/app/student/learners/${e.user_id}`}>{e.name}</Link> : e.name}
          {e.is_me && <Badge variant="blue">You</Badge>}
        </span>
      ),
    },
    { key: "points", header: "Points" },
    { key: "solved", header: "Challenges solved" },
  ];

  return (
    <div className="ca-page-stack">
      <PageHeader
        eyebrow="Community"
        title="Leaderboard"
        description="Ranked by points from challenges, labs and badges. Ties go to whoever reached the score first. “This week” counts the last 7 days."
      />
      <div className="ca-pill-tabs" role="tablist" aria-label="Leaderboard period">
        {PERIODS.map(([value, label]) => (
          <button key={value} type="button" role="tab" aria-selected={period === value}
            className={`ca-pill-tab${period === value ? " ca-pill-tab--active" : ""}`} onClick={() => setPeriod(value)}>
            {label}
          </button>
        ))}
      </div>

      {error && <Alert variant="error" title="Could not load the leaderboard">{error.message}</Alert>}
      {loading && !data && <Spinner label="Loading leaderboard…" />}
      {data && (
        <>
          <div className="ca-ctf-summary">
            <StatCard label="Your rank" value={me ? `#${me.rank}` : "—"} icon={Trophy}
              caption={me ? `of ${data.total_ranked + (me.hidden ? 1 : 0)} ranked learners` : "Solve a challenge to be ranked"} />
            <StatCard label="Your points" value={me ? me.points : 0} caption={PERIODS.find(([v]) => v === period)[1]} />
            <StatCard label="Solved" value={me ? me.solved : 0} caption="Challenges in this period" />
          </div>
          {me?.hidden && (
            <Alert variant="info" title="You are hidden from this leaderboard">
              Other learners cannot see you. Change this in <Link to="/app/student/settings">Settings</Link>.
            </Alert>
          )}
          {data.entries.length === 0 ? (
            <EmptyState icon={Trophy} title="Nobody has scored yet">
              <Link to="/app/student/ctf">Solve a challenge</Link> to take the first place.
            </EmptyState>
          ) : (
            <Card>
              <CardContent>
                <Table columns={columns} rows={data.entries.map((e) => ({ ...e, id: e.user_id }))} />
              </CardContent>
            </Card>
          )}
        </>
      )}
    </div>
  );
}
