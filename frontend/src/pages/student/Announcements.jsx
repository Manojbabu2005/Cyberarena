/**
 * FILE: src/pages/student/Announcements.jsx
 * PURPOSE: Announcements meant for the signed-in user: the platform's and those
 * of their courses (Phase 8). The server decides which ones; GET /me/announcements.
 */
import { Link } from "react-router-dom";
import { Megaphone } from "lucide-react";

import { Markdown } from "../../components/learning/Markdown";
import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge, Card, CardContent, EmptyState, Spinner } from "../../components/ui";
import { useAsync } from "../../hooks/useAsync";
import { gamification } from "../../services/gamificationService";
import "../../components/gamification/Gamification.css";

export function Announcements() {
  const { data, error } = useAsync(() => gamification.announcements(), []);
  return (
    <div className="ca-page-stack">
      <PageHeader eyebrow="Community" title="Announcements" description="News from CyberArena and from the courses you are enrolled in." />
      {error && <Alert variant="error">{error.message}</Alert>}
      {!data && !error && <Spinner label="Loading announcements…" />}
      {data?.length === 0 && <EmptyState icon={Megaphone} title="No announcements">There is no news for you at the moment.</EmptyState>}
      {data?.length > 0 && (
        <ul className="ca-news">
          {data.map((a) => (
            <li key={a.id}>
              <Card><CardContent>
                <div className="ca-news__head">
                  <h2>{a.title}</h2>
                  {a.course ? <Link to={`/app/student/courses/${a.course.slug}`}><Badge variant="blue">{a.course.title}</Badge></Link> : <Badge>CyberArena</Badge>}
                </div>
                <Markdown>{a.body}</Markdown>
                <p className="ca-news__meta">{a.author ? `${a.author} · ` : ""}{new Date(a.published_at).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" })}</p>
              </CardContent></Card>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
