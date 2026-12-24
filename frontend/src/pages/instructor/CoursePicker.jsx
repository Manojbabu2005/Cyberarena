/**
 * FILE: src/pages/instructor/CoursePicker.jsx
 * PURPOSE: "Which course?" for the Lessons and Student Progress pages. Keeps
 * the choice in the URL (?course=<id>) and starts with the first course (Phase 7).
 */
import { Link, useSearchParams } from "react-router-dom";

import { Alert, EmptyState, FormField, Select, Spinner } from "../../components/ui";
import { useAsync } from "../../hooks/useAsync";
import { manageCourses } from "../../services/manageService";

export function CoursePicker({ children }) {
  const [params, setParams] = useSearchParams();
  const { data, error } = useAsync(() => manageCourses.list(), []);
  if (error) return <Alert variant="error">{error.message}</Alert>;
  if (!data) return <Spinner label="Loading courses…" />;
  if (data.length === 0) return <EmptyState title="No courses yet" action={<Link to="/app/instructor/courses?edit=new">New course</Link>}>Create a course first.</EmptyState>;
  const course = data.find((c) => String(c.id) === params.get("course")) || data[0];
  return (
    <>
      <FormField id="pick-course" label="Course">
        <Select id="pick-course" value={course.id} onChange={(e) => setParams({ course: e.target.value })}>
          {data.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
        </Select>
      </FormField>
      {children(course)}
    </>
  );
}
