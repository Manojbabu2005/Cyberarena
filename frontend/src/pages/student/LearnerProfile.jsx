/**
 * FILE: src/pages/student/LearnerProfile.jsx
 * PURPOSE: Public profile of a learner (Phase 8), opened from the leaderboard.
 * Private profiles answer 404; owners can always preview their own.
 */
import { Link, useParams } from "react-router-dom";
import { UserX } from "lucide-react";

import { BadgeGrid, LevelCard } from "../../components/gamification/Badges";
import { Alert, Avatar, Card, CardContent, CardHeader, CardTitle, EmptyState, Spinner } from "../../components/ui";
import { useAsync } from "../../hooks/useAsync";
import { gamification } from "../../services/gamificationService";
import "./MyProfile.css";

export function LearnerProfile() {
  const { id } = useParams();
  const { data: p, error } = useAsync(() => gamification.learner(id), [id]);
  if (error?.status === 404) return <EmptyState icon={UserX} title="Profile not available" action={<Link to="/app/student/leaderboard">Back to the leaderboard</Link>}>It does not exist or is private.</EmptyState>;
  if (error) return <Alert variant="error">{error.message}</Alert>;
  if (!p) return <Spinner label="Loading profile…" />;
  return (
    <div className="ca-page-stack">
      {p.is_me && !p.is_public && <Alert variant="info" title="Only you can see this">Your profile is private. Make it public in <Link to="/app/student/settings">Settings</Link>.</Alert>}
      <Card><CardContent>
        <div className="ca-profile-head">
          <Avatar name={p.name} src={p.avatar_url} size={96} />
          <div className="ca-profile-head__info">
            <h1 className="ca-profile-name">{p.name}</h1>
            <p className="ca-profile-meta">Member since {new Date(p.member_since).toLocaleDateString(undefined, { month: "long", year: "numeric" })}</p>
            {p.bio && <p className="ca-profile-bio">{p.bio}</p>}
            {p.skills.length > 0 && <ul className="ca-skills">{p.skills.map((s) => <li key={s} className="ca-skill">{s}</li>)}</ul>}
          </div>
        </div>
      </CardContent></Card>
      {p.level && <Card><CardContent><LevelCard level={p.level} /></CardContent></Card>}
      <Card>
        <CardHeader><CardTitle>Badges ({p.achievements.length})</CardTitle></CardHeader>
        <CardContent>{p.achievements.length ? <BadgeGrid items={p.achievements} /> : <p className="ca-profile-meta">None yet.</p>}</CardContent>
      </Card>
      <Card>
        <CardHeader><CardTitle>Completed courses</CardTitle></CardHeader>
        <CardContent>
          {p.completed_courses.length ? (
            <ul className="ca-profile-courses">{p.completed_courses.map((c) => (
              <li key={c.slug}><Link className="ca-text-link" to={`/app/student/courses/${c.slug}`}>{c.title}</Link><span className="ca-profile-meta">{new Date(c.completed_at).toLocaleDateString()}</span></li>))}
            </ul>
          ) : <p className="ca-profile-meta">None yet.</p>}
        </CardContent>
      </Card>
    </div>
  );
}
