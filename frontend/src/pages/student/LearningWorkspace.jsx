/**
 * FILE: src/pages/student/LearningWorkspace.jsx
 *
 * PURPOSE:
 *   Spec page 14, the learning workspace:
 *     * left: course outline with completion ticks (GET /learning/courses/:slug)
 *     * main: lesson — video, Markdown content, resources, quiz or
 *       "Mark complete", previous / next navigation (GET /learning/lessons/:id)
 *   Opening a lesson records it as "last opened", which powers Resume.
 *
 * ROUTES (see App.jsx):
 *   /app/student/workspace                      -> WorkspaceHome: resume most recent course
 *   /app/student/learn/:slug                    -> CourseResume: jump to the resume lesson
 *   /app/student/learn/:slug/lessons/:lessonId  -> LearningWorkspace
 */
import { useState } from "react";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, ArrowRight, CheckCircle2, Download, ExternalLink, TerminalSquare } from "lucide-react";

import { Alert, Badge, Button, Card, CardContent, EmptyState, ProgressBar, Spinner } from "../../components/ui";
import { Markdown } from "../../components/learning/Markdown";
import { QuizPanel } from "../../components/learning/QuizPanel";
import { Syllabus } from "../../components/learning/Syllabus";
import { learning } from "../../services/learningService";
import { useAsync } from "../../hooks/useAsync";
import "../../components/learning/Learning.css";
import "../../components/learning/Catalog.css";

export function WorkspaceHome() {
  const { data: resume, error, loading } = useAsync(() => learning.resume(), []);
  if (loading) return <Spinner fullPage label="Finding where you left off…" />;
  if (error) return <Alert variant="error">{error.message}</Alert>;
  if (!resume) {
    return (
      <EmptyState icon={TerminalSquare} title="Nothing to resume yet" action={<Link to="/app/student/courses">Browse courses</Link>}>
        Enrol in a course and it will open here.
      </EmptyState>
    );
  }
  return <Navigate to={`/app/student/learn/${resume.course_slug}/lessons/${resume.lesson_id}`} replace />;
}

export function CourseResume() {
  const { slug } = useParams();
  const { data: outline, error, loading } = useAsync(() => learning.outline(slug), [slug]);
  if (loading) return <Spinner fullPage label="Opening course…" />;
  if (error) return <WorkspaceError error={error} slug={slug} />;
  const lessonId = outline.enrollment?.resume_lesson_id ?? outline.syllabus[0]?.lessons[0]?.id;
  if (!lessonId) return <EmptyState title="This course has no lessons yet" />;
  return <Navigate to={`/app/student/learn/${slug}/lessons/${lessonId}`} replace />;
}

function WorkspaceError({ error, slug }) {
  const notEnrolled = error.code === "not_enrolled";
  return (
    <EmptyState
      title={notEnrolled ? "Enrol to start learning" : "Could not open this lesson"}
      action={<Link to={`/app/student/courses/${slug}`}>Go to the course page</Link>}
    >
      {error.message}
    </EmptyState>
  );
}

export function LearningWorkspace() {
  const { slug, lessonId } = useParams();
  const navigate = useNavigate();
  const outline = useAsync(() => learning.outline(slug), [slug]);
  const lesson = useAsync(() => learning.lesson(lessonId), [lessonId]);
  const [completing, setCompleting] = useState(false);
  const [actionError, setActionError] = useState("");

  if ((outline.loading && !outline.data) || (lesson.loading && !lesson.data)) return <Spinner fullPage label="Loading lesson…" />;
  if (outline.error || lesson.error) return <WorkspaceError error={outline.error || lesson.error} slug={slug} />;

  const course = outline.data;
  const current = lesson.data;
  const lessonUrl = (id) => `/app/student/learn/${slug}/lessons/${id}`;

  const refreshProgress = async () => {
    await Promise.all([outline.reload(), lesson.reload()]);
  };

  const markComplete = async () => {
    setCompleting(true);
    setActionError("");
    try {
      await learning.completeLesson(current.id);
      await refreshProgress();
    } catch (err) {
      setActionError(err.message);
    } finally {
      setCompleting(false);
    }
  };

  return (
    <div className="ca-workspace">
      <aside className="ca-workspace__outline" aria-label="Course outline">
        <Link to={`/app/student/courses/${slug}`} className="ca-lesson__crumbs"><ArrowLeft size={14} aria-hidden="true" /> {course.title}</Link>
        {course.enrollment && (
          <ProgressBar value={course.enrollment.progress_percent} label="Course progress" />
        )}
        {course.enrollment?.completed && <Badge variant="success">Course completed</Badge>}
        <Syllabus syllabus={course.syllabus} showStatus linkTo={(l) => lessonUrl(l.id)} activeLessonId={current.id} />
      </aside>

      <article className="ca-workspace__main">
        <header>
          <div className="ca-lesson__crumbs">
            {current.module.title} · Lesson {current.position.number} of {current.position.total}
            {current.preview && " · Preview (progress is not saved)"}
          </div>
          <h1 className="ca-lesson__title">{current.title}</h1>
        </header>

        {current.video_embed_url && (
          <div className="ca-lesson__video">
            <iframe
              src={current.video_embed_url}
              title={`Video: ${current.title}`}
              allow="accelerometer; encrypted-media; picture-in-picture"
              allowFullScreen
              referrerPolicy="strict-origin-when-cross-origin"
              sandbox="allow-scripts allow-same-origin allow-presentation"
            />
          </div>
        )}

        <Card><CardContent><Markdown>{current.content}</Markdown></CardContent></Card>

        {current.resources.length > 0 && (
          <Card>
            <CardContent>
              <h2 className="ca-settings__title">Resources</h2>
              <ul className="ca-lesson__resources">
                {current.resources.map((r) => (
                  <li key={r.id}>
                    <a href={r.url} target="_blank" rel="noopener noreferrer">
                      {r.resource_type === "download" ? <Download size={15} aria-hidden="true" /> : <ExternalLink size={15} aria-hidden="true" />}
                      {r.title}
                    </a>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>
        )}

        {current.quiz ? (
          <QuizPanel key={current.quiz.id} quizId={current.quiz.id} preview={current.preview} onPassed={refreshProgress} />
        ) : (
          <Card>
            <CardContent>
              <div className="ca-lesson__complete">
                {current.completed ? (
                  <span className="ca-quiz__feedback--ok"><CheckCircle2 size={16} aria-hidden="true" /> Lesson completed</span>
                ) : (
                  <span className="ca-catalog__instructor">Finished reading? Mark the lesson complete to track your progress.</span>
                )}
                {!current.completed && !current.preview && (
                  <Button onClick={markComplete} disabled={completing}>{completing ? "Saving…" : "Mark complete"}</Button>
                )}
              </div>
              {actionError && <Alert variant="error">{actionError}</Alert>}
            </CardContent>
          </Card>
        )}

        <nav className="ca-lesson__nav" aria-label="Lesson navigation">
          {current.previous ? (
            <Button variant="outline" onClick={() => navigate(lessonUrl(current.previous.id))}>
              <ArrowLeft size={15} aria-hidden="true" /> {current.previous.title}
            </Button>
          ) : <span />}
          {current.next ? (
            <Button onClick={() => navigate(lessonUrl(current.next.id))}>
              {current.next.title} <ArrowRight size={15} aria-hidden="true" />
            </Button>
          ) : (
            <Button variant="outline" onClick={() => navigate(`/app/student/courses/${slug}`)}>Back to course</Button>
          )}
        </nav>
      </article>
    </div>
  );
}
