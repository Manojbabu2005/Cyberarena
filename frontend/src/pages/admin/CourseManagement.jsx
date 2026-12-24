/**
 * FILE: src/pages/admin/CourseManagement.jsx
 *
 * PURPOSE:
 *   Admin view of all courses, plus learning paths and categories (Phase 7).
 *   ?view=paths | categories selects the other two lists.
 *
 * CONNECTIONS:
 *   pages/shared/CourseManagement.jsx, ./LearningPathAdmin.jsx, ./CategoryAdmin.jsx; route /app/admin/courses.
 */
import { useSearchParams } from "react-router-dom";

import { Tabs } from "../../components/ui";
import { CourseManagement as SharedCourseManagement } from "../shared/CourseManagement";
import { CategoryAdmin } from "./CategoryAdmin";
import { LearningPathAdmin } from "./LearningPathAdmin";

const VIEWS = [["courses", "Courses"], ["paths", "Learning paths"], ["categories", "Categories"]];

export function CourseManagement() {
  const [params, setParams] = useSearchParams();
  const view = params.get("view") || "courses";
  return (
    <SharedCourseManagement
      role="admin"
      extra={{
        active: view !== "courses",
        tabs: <Tabs label="Course administration" items={VIEWS} value={view} onChange={(key) => setParams(key === "courses" ? {} : { view: key })} />,
        content: view === "paths" ? <LearningPathAdmin /> : view === "categories" ? <CategoryAdmin /> : null,
      }}
    />
  );
}
