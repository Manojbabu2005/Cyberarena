/**
 * FILE: src/components/learning/PathCard.jsx
 * PURPOSE: Learning-path card with course count, duration and (if enrolled) progress.
 */
import { Link } from "react-router-dom";
import { Clock, Layers } from "lucide-react";

import { Card, CardDescription, CardFooter, CardHeader, CardTitle, ProgressBar } from "../ui";
import { DifficultyBadge } from "./CourseCard";
import { formatMinutes } from "../../services/learningService";

export function PathCard({ path, basePath = "/learning-paths" }) {
  const progress = path.progress;
  return (
    <Card interactive>
      <CardHeader stack flushBottom>
        <div className="ca-catalog__top">
          <DifficultyBadge value={path.difficulty} />
          <div className="ca-catalog__meta">
            <span className="ca-catalog__meta-item"><Layers size={14} aria-hidden="true" /> {path.course_count} courses</span>
            <span className="ca-catalog__meta-item"><Clock size={14} aria-hidden="true" /> {formatMinutes(path.estimated_minutes)}</span>
          </div>
        </div>
        <CardTitle>
          <Link className="ca-course-card__link" to={`${basePath}/${path.slug}`}>{path.title}</Link>
        </CardTitle>
        <CardDescription>{path.summary}</CardDescription>
      </CardHeader>
      <CardFooter>
        {progress?.enrolled ? (
          <div className="ca-course-card__progress">
            <ProgressBar value={progress.progress_percent} label={`${path.title} progress`} size="sm" />
            <span className="ca-catalog__instructor">{progress.completed_courses} of {path.course_count} courses completed</span>
          </div>
        ) : (
          <span className="ca-catalog__instructor">{path.category?.name}</span>
        )}
      </CardFooter>
    </Card>
  );
}
