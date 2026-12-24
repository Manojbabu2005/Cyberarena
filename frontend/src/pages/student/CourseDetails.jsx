/**
 * FILE: src/pages/student/CourseDetails.jsx
 *
 * PURPOSE:
 *   Course details page (spec page 13): description, difficulty, category,
 *   instructor, prerequisites, syllabus, enrolment and progress.
 *   Rendered both publicly (/courses/:slug) and inside the app
 *   (/app/student/courses/:slug); `area` switches the link targets.
 *
 * FLOW:
 *   GET /catalog/courses/:slug  (includes my enrolment if logged in)
 *   "Enrol" -> POST /learning/courses/:slug/enroll -> open the workspace
 *   Anonymous visitors are sent to /login and returned here afterwards.
 */
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useSelector } from "react-redux";
import { ArrowLeft, BookOpen, Clock, HelpCircle, Layers, User } from "lucide-react";

import { Alert, Button, Card, CardContent, EmptyState, ProgressBar, Spinner } from "../../components/ui";
import { DifficultyBadge } from "../../components/learning/CourseCard";
import { Markdown } from "../../components/learning/Markdown";
import { Syllabus } from "../../components/learning/Syllabus";
import { catalog, formatMinutes, learning } from "../../services/learningService";
import { useAsync } from "../../hooks/useAsync";
import "../../components/learning/Learning.css";

export function CourseDetails({ area = "app" }) {
  const { slug } = useParams();
  const navigate = useNavigate();
  const user = useSelector((state) => state.auth.user);
  const { data: course, error, loading } = useAsync(() => catalog.course(slug), [slug, user?.id]);
  const [enrolling, setEnrolling] = useState(false);
  const [enrolError, setEnrolError] = useState("");

  const catalogPath = area === "public" ? "/courses" : "/app/student/courses";
  const workspacePath = `/app/student/learn/${slug}`;

  if (loading && !course) return <Spinner fullPage label="Loading course…" />;
  if (error) {
    return (
      <div className="ca-container ca-page-stack">
        <EmptyState title={error.status === 404 ? "Course not found" : "Could not load course"} action={<Link to={catalogPath}>Back to courses</Link>}>
          {error.status === 404 ? "This course does not exist or is not published." : error.message}
        </EmptyState>
      </div>
    );
  }

  const enrollment = course.enrollment;

  const enrol = async () => {
    if (!user) {
      navigate("/login", { state: { from: `/courses/${slug}` } });
      return;
    }
    setEnrolling(true);
    setEnrolError("");
    try {
      await learning.enroll(slug);
      navigate(workspacePath);
    } catch (err) {
      setEnrolError(err.message);
      setEnrolling(false);
    }
  };

  return (
    <div className={area === "public" ? "ca-container ca-page-stack" : "ca-page-stack"}>
      <Link to={catalogPath} className="ca-lesson__crumbs"><ArrowLeft size={14} aria-hidden="true" /> All courses</Link>
      <div className="ca-course">
        <div>
          <div className="ca-course__hero">
            <div className="ca-catalog__top">
              <DifficultyBadge value={course.difficulty} />
              {course.category && <span className="ca-catalog__meta">{course.category.name}</span>}
            </div>
            <h1>{course.title}</h1>
            <p className="ca-course__lead">{course.summary}</p>
            <div className="ca-course__facts">
              {course.instructor && <span><User size={15} aria-hidden="true" /> {course.instructor.full_name}</span>}
              <span><Layers size={15} aria-hidden="true" /> {course.module_count} modules</span>
              <span><BookOpen size={15} aria-hidden="true" /> {course.lesson_count} lessons</span>
              <span><HelpCircle size={15} aria-hidden="true" /> {course.quiz_count} quizzes</span>
              <span><Clock size={15} aria-hidden="true" /> {formatMinutes(course.estimated_minutes)}</span>
            </div>
          </div>

          {course.description && (
            <section className="ca-course__section">
              <h2>About this course</h2>
              <Markdown>{course.description}</Markdown>
            </section>
          )}
          {course.prerequisites && (
            <section className="ca-course__section">
              <h2>Prerequisites</h2>
              <Markdown>{course.prerequisites}</Markdown>
            </section>
          )}
          <section className="ca-course__section">
            <h2>Syllabus</h2>
            <Syllabus
              syllabus={course.syllabus}
              showStatus={Boolean(enrollment)}
              linkTo={enrollment ? (lesson) => `${workspacePath}/lessons/${lesson.id}` : null}
            />
          </section>
        </div>

        <aside className="ca-course__aside">
          <Card>
            <CardContent>
              {enrollment ? (
                <>
                  <p className="ca-catalog__instructor">{enrollment.completed ? "You completed this course." : "Your progress"}</p>
                  {enrollment.completed && <Link className="ca-text-link" to="/app/student/achievements">See your certificate</Link>}
                  <ProgressBar value={enrollment.progress_percent} label="Course progress" />
                  <p className="ca-catalog__instructor">{enrollment.completed_lessons} of {enrollment.total_lessons} lessons complete</p>
                  <Button fullWidth onClick={() => navigate(`${workspacePath}/lessons/${enrollment.resume_lesson_id}`)}>
                    {enrollment.completed_lessons === 0 ? "Start learning" : "Continue learning"}
                  </Button>
                </>
              ) : (
                <>
                  <p className="ca-catalog__instructor">Free for every CyberArena account.</p>
                  <Button fullWidth onClick={enrol} disabled={enrolling}>
                    {enrolling ? "Enrolling…" : user ? "Enrol for free" : "Log in to enrol"}
                  </Button>
                </>
              )}
              {enrolError && <Alert variant="error">{enrolError}</Alert>}
            </CardContent>
          </Card>
          {course.learning_paths?.length > 0 && (
            <Card>
              <CardContent>
                <p className="ca-catalog__instructor">Part of</p>
                {course.learning_paths.map((p) => (
                  <div key={p.slug}>
                    <Link className="ca-text-link" to={area === "public" ? `/learning-paths/${p.slug}` : `/app/student/learning-paths/${p.slug}`}>{p.title}</Link>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}
        </aside>
      </div>
    </div>
  );
}
