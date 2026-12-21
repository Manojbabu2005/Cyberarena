/**
 * FILE: src/pages/student/Courses.jsx
 *
 * PURPOSE:
 *   "Courses" in the student app: my enrolled courses with progress
 *   (GET /learning/enrollments), then the full catalogue to enrol in more.
 */
import { BookOpen } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Alert, EmptyState, Spinner } from "../../components/ui";
import { CourseCard } from "../../components/learning/CourseCard";
import { CourseCatalog } from "../../components/learning/CourseCatalog";
import { learning } from "../../services/learningService";
import { useAsync } from "../../hooks/useAsync";
import "../public/Catalog.css";
import "../../components/learning/Learning.css";

export function StudentCourses() {
  const { data, error, loading } = useAsync(() => learning.enrollments(), []);
  return (
    <div className="ca-page-stack ca-catalog">
      <PageHeader eyebrow="Learning" title="My courses" description="Pick up where you left off, or enrol in something new." />
      {error && <Alert variant="error">{error.message}</Alert>}
      {loading && !data && <Spinner label="Loading your courses…" />}
      {data && data.length === 0 && (
        <EmptyState icon={BookOpen} title="You are not enrolled in any course yet">Browse the catalogue below and enrol for free.</EmptyState>
      )}
      {data && data.length > 0 && (
        <div className="ca-catalog__grid">
          {data.map((course) => <CourseCard key={course.id} course={course} basePath="/app/student/courses" />)}
        </div>
      )}
      <PageHeader title="Browse the catalogue" />
      <CourseCatalog basePath="/app/student/courses" />
    </div>
  );
}
