/**
 * FILE: src/pages/student/MyLearningPaths.jsx
 *
 * PURPOSE:
 *   Spec page 12: the learning paths I enrolled in, with completion
 *   percentage and per-course progression (GET /learning/paths).
 */
import { Link } from "react-router-dom";
import { GraduationCap } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge, Card, CardContent, EmptyState, ProgressBar, Spinner } from "../../components/ui";
import { learning } from "../../services/learningService";
import { useAsync } from "../../hooks/useAsync";
import "../../components/learning/Learning.css";

export function MyLearningPaths() {
  const { data, error, loading } = useAsync(() => learning.paths(), []);
  return (
    <div className="ca-page-stack">
      <PageHeader eyebrow="Learning" title="My learning paths" description="Your enrolled paths and how far you have come." />
      {error && <Alert variant="error">{error.message}</Alert>}
      {loading && !data && <Spinner label="Loading learning paths…" />}
      {data && data.length === 0 && (
        <EmptyState icon={GraduationCap} title="No learning paths yet" action={<Link to="/app/student/learning-paths/browse">Browse learning paths</Link>}>
          A path is an ordered set of courses. Enrolling in a path enrols you in all of its courses.
        </EmptyState>
      )}
      {data?.map((path) => (
        <Card key={path.id}>
          <CardContent>
            <div className="ca-quiz__head">
              <h2><Link className="ca-text-link" to={`/app/student/learning-paths/${path.slug}`}>{path.title}</Link></h2>
              {path.progress.progress_percent === 100 && <Badge variant="success">Completed</Badge>}
            </div>
            <ProgressBar value={path.progress.progress_percent} label={`${path.title} progress`} />
            <ol className="ca-syllabus__list">
              {path.courses.map((course) => (
                <li key={course.id} className="ca-syllabus__item">
                  <Link to={`/app/student/courses/${course.slug}`}>{course.title}</Link>
                  <span className="ca-syllabus__meta">
                    {course.enrollment ? `${course.enrollment.progress_percent}%` : "not started"}
                  </span>
                </li>
              ))}
            </ol>
          </CardContent>
        </Card>
      ))}
      {data && data.length > 0 && <Link className="ca-text-link" to="/app/student/learning-paths/browse">Browse more learning paths</Link>}
    </div>
  );
}
