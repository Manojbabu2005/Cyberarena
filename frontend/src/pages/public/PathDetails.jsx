/**
 * FILE: src/pages/public/PathDetails.jsx
 *
 * PURPOSE:
 *   Learning-path page: ordered courses, overall progress, and "Enrol in
 *   path" (which enrols the learner in every course of the path).
 *   Shared by /learning-paths/:slug (public) and /app/student/learning-paths/:slug.
 */
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useSelector } from "react-redux";
import { ArrowLeft } from "lucide-react";

import { Alert, Button, Card, CardContent, EmptyState, ProgressBar, Spinner } from "../../components/ui";
import { CourseCard, DifficultyBadge } from "../../components/learning/CourseCard";
import { Markdown } from "../../components/learning/Markdown";
import { catalog, formatMinutes, learning } from "../../services/learningService";
import { useAsync } from "../../hooks/useAsync";
import "../../components/learning/Learning.css";

export function PathDetails({ area = "public" }) {
  const { slug } = useParams();
  const navigate = useNavigate();
  const user = useSelector((state) => state.auth.user);
  const { data: path, error, loading, setData } = useAsync(() => catalog.path(slug), [slug, user?.id]);
  const [busy, setBusy] = useState(false);
  const [enrolError, setEnrolError] = useState("");
  const listPath = area === "public" ? "/learning-paths" : "/app/student/learning-paths";
  const courseBase = area === "public" ? "/courses" : "/app/student/courses";

  if (loading && !path) return <Spinner fullPage label="Loading learning path…" />;
  if (error) {
    return (
      <div className="ca-container ca-page-stack">
        <EmptyState title="Learning path not found" action={<Link to={listPath}>Back to learning paths</Link>}>{error.message}</EmptyState>
      </div>
    );
  }

  const enrol = async () => {
    if (!user) {
      navigate("/login", { state: { from: `/learning-paths/${slug}` } });
      return;
    }
    setBusy(true);
    setEnrolError("");
    try {
      setData(await learning.enrollPath(slug));
    } catch (err) {
      setEnrolError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className={area === "public" ? "ca-container ca-page-stack" : "ca-page-stack"}>
      <Link to={listPath} className="ca-lesson__crumbs"><ArrowLeft size={14} aria-hidden="true" /> All learning paths</Link>
      <div className="ca-course">
        <div>
          <div className="ca-course__hero">
            <div className="ca-catalog__top"><DifficultyBadge value={path.difficulty} /></div>
            <h1>{path.title}</h1>
            <p className="ca-course__lead">{path.summary}</p>
            <div className="ca-course__facts">
              <span>{path.course_count} courses</span>
              <span>{formatMinutes(path.estimated_minutes)}</span>
            </div>
          </div>
          {path.description && (
            <section className="ca-course__section"><Markdown>{path.description}</Markdown></section>
          )}
          <section className="ca-course__section">
            <h2>Courses in this path</h2>
            <div className="ca-path-courses">
              {path.courses.map((course) => <CourseCard key={course.id} course={course} basePath={courseBase} />)}
            </div>
          </section>
        </div>
        <aside className="ca-course__aside">
          <Card>
            <CardContent>
              {path.progress?.enrolled ? (
                <>
                  <p className="ca-catalog__instructor">Path progress</p>
                  <ProgressBar value={path.progress.progress_percent} label="Path progress" />
                  <p className="ca-catalog__instructor">{path.progress.completed_courses} of {path.course_count} courses completed</p>
                  <Button fullWidth onClick={() => navigate("/app/student/workspace")}>Continue learning</Button>
                </>
              ) : (
                <Button fullWidth onClick={enrol} disabled={busy}>
                  {busy ? "Enrolling…" : user ? "Enrol in this path" : "Log in to enrol"}
                </Button>
              )}
              {enrolError && <Alert variant="error">{enrolError}</Alert>}
            </CardContent>
          </Card>
        </aside>
      </div>
    </div>
  );
}
