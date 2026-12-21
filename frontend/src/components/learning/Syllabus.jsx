/**
 * FILE: src/components/learning/Syllabus.jsx
 *
 * PURPOSE:
 *   Module/lesson list used on the course page (plain titles) and in the
 *   workspace sidebar (links, completion ticks, current lesson highlighted).
 */
import { Link } from "react-router-dom";
import { CheckCircle2, Circle, HelpCircle, PlayCircle } from "lucide-react";

export function Syllabus({ syllabus, linkTo, activeLessonId, showStatus = false }) {
  return (
    <div className="ca-syllabus">
      {syllabus.map((module, index) => (
        <section key={module.id} className="ca-syllabus__module" aria-label={`Module ${index + 1}: ${module.title}`}>
          <h3>{index + 1}. {module.title}</h3>
          <ol className="ca-syllabus__list">
            {module.lessons.map((lesson) => {
              const active = lesson.id === activeLessonId;
              const title = linkTo ? (
                <Link to={linkTo(lesson)} aria-current={active ? "page" : undefined}>{lesson.title}</Link>
              ) : (
                <span className="ca-syllabus__title">{lesson.title}</span>
              );
              return (
                <li key={lesson.id} className={`ca-syllabus__item${active ? " ca-syllabus__item--active" : ""}`}>
                  {showStatus &&
                    (lesson.completed ? (
                      <CheckCircle2 size={16} className="ca-syllabus__done" aria-label="Completed" />
                    ) : (
                      <Circle size={16} className="ca-syllabus__todo" aria-label="Not completed" />
                    ))}
                  {title}
                  <span className="ca-syllabus__meta">
                    {lesson.has_video && <PlayCircle size={14} aria-label="Video" />}
                    {lesson.has_quiz && <HelpCircle size={14} aria-label="Quiz" />}
                    {lesson.estimated_minutes} min
                  </span>
                </li>
              );
            })}
          </ol>
        </section>
      ))}
    </div>
  );
}
