/**
 * FILE: src/pages/instructor/CourseManagement.jsx
 * PURPOSE: Instructor view of course management (own courses, submit for review).
 * CONNECTIONS: pages/shared/CourseManagement.jsx; route /app/instructor/courses.
 */
import { CourseManagement as SharedCourseManagement } from "../shared/CourseManagement";

export function CourseManagement() {
  return <SharedCourseManagement role="instructor" />;
}
