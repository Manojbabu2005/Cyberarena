/**
 * FILE: src/components/learning/CourseCard.jsx
 *
 * PURPOSE:
 *   Catalogue / "my courses" card. Shows the learner's progress when the
 *   API included an `enrollment` object, otherwise a "View course" action.
 *   `basePath` decides whether links stay in the public site or the app.
 */
import { Link } from "react-router-dom";
import { BookOpen, Clock, HelpCircle } from "lucide-react";

import { Badge, Card, CardDescription, CardFooter, CardHeader, CardTitle, ProgressBar } from "../ui";
import { formatMinutes } from "../../services/learningService";
import "./Catalog.css";

export const difficultyVariant = { beginner: "success", intermediate: "warning", advanced: "danger" };

export function DifficultyBadge({ value }) {
  return <Badge variant={difficultyVariant[value] || "neutral"}>{value}</Badge>;
}

export function CourseCard({ course, basePath = "/courses" }) {
  const enrollment = course.enrollment;
  return (
    <Card interactive className="ca-course-card">
      <CardHeader stack flushBottom>
        <div className="ca-catalog__top">
          <DifficultyBadge value={course.difficulty} />
          {course.category && <span className="ca-catalog__meta">{course.category.name}</span>}
        </div>
        <CardTitle>
          <Link className="ca-course-card__link" to={`${basePath}/${course.slug}`}>
            {course.title}
          </Link>
        </CardTitle>
        <CardDescription>{course.summary}</CardDescription>
        <div className="ca-catalog__meta">
          <span className="ca-catalog__meta-item"><BookOpen size={14} aria-hidden="true" /> {course.lesson_count} lessons</span>
          <span className="ca-catalog__meta-item"><HelpCircle size={14} aria-hidden="true" /> {course.quiz_count} quizzes</span>
          <span className="ca-catalog__meta-item"><Clock size={14} aria-hidden="true" /> {formatMinutes(course.estimated_minutes)}</span>
        </div>
      </CardHeader>
      <CardFooter>
        {enrollment ? (
          <div className="ca-course-card__progress">
            <ProgressBar value={enrollment.progress_percent} label={`${course.title} progress`} size="sm" />
            <span className="ca-catalog__instructor">
              {enrollment.completed ? "Completed" : `${enrollment.completed_lessons} of ${enrollment.total_lessons} lessons`}
            </span>
          </div>
        ) : (
          <span className="ca-catalog__instructor">{course.instructor ? `By ${course.instructor.full_name}` : ""}</span>
        )}
      </CardFooter>
    </Card>
  );
}
