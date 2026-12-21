/**
 * FILE: src/pages/public/Courses.jsx
 * PURPOSE: Public course catalogue (spec page 4) backed by GET /catalog/courses.
 */
import { PageHeader } from "../../components/PageHeader";
import { CourseCatalog } from "../../components/learning/CourseCatalog";
import "./Catalog.css";

export function Courses() {
  return (
    <div className="ca-container ca-page-stack ca-catalog">
      <PageHeader eyebrow="Courses" title="Course catalogue" description="Free security and networking courses with lessons, quizzes and progress tracking." />
      <CourseCatalog basePath="/courses" />
    </div>
  );
}
