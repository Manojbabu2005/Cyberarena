/**
 * FILE: src/pages/instructor/StudentProgress.jsx
 * PURPOSE: Page 30 — progress of the learners in one course, including who
 * needs attention and a lesson-by-lesson view (Phase 7).
 * CONNECTIONS: components/analytics/CourseInsights.jsx; GET /analytics/courses/:id/learners.
 */
import { CourseInsights, LearnerTable } from "../../components/analytics/CourseInsights";
import { PageHeader } from "../../components/PageHeader";
import { CoursePicker } from "./CoursePicker";

export function StudentProgress() {
  return (
    <div className="ca-page-stack">
      <PageHeader eyebrow="Teaching" title="Student progress" description="See who is moving forward, who has finished and who may need help." />
      <CoursePicker>
        {(course) => (
          <div key={course.id} className="ca-page-stack">
            <LearnerTable courseId={course.id} />
            <CourseInsights courseId={course.id} />
          </div>
        )}
      </CoursePicker>
    </div>
  );
}
