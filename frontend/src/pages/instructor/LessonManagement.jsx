/**
 * FILE: src/pages/instructor/LessonManagement.jsx
 *
 * PURPOSE:
 *   Page 28 — quick way to the lessons of a course: choose the course, see
 *   what each lesson contains, open it in the editor (Phase 7). Writing itself
 *   happens in pages/shared/course/LessonEditor.jsx.
 */
import { Link } from "react-router-dom";

import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge, Card, CardContent, CardHeader, CardTitle, Spinner, Table } from "../../components/ui";
import { useAsync } from "../../hooks/useAsync";
import { formatMinutes } from "../../services/learningService";
import { manageCourses, plural } from "../../services/manageService";
import { CoursePicker } from "./CoursePicker";

function LessonList({ courseId }) {
  const { data, error } = useAsync(() => manageCourses.get(courseId), [courseId]);
  if (error) return <Alert variant="error">{error.message}</Alert>;
  if (!data) return <Spinner label="Loading lessons…" />;
  const url = `/app/instructor/courses?edit=${courseId}&tab=content`;
  const rows = data.modules.flatMap((m) => m.lessons.map((l) => ({ ...l, module: m.title })));
  return (
    <Card>
      <CardHeader><CardTitle>{plural(rows.length, "lesson")}</CardTitle><Link to={url}>Add or reorder lessons</Link></CardHeader>
      <CardContent>
        <Table rows={rows} emptyMessage="This course has no lessons yet." columns={[
          { key: "title", header: "Lesson", render: (l) => <Link to={`${url}&lesson=${l.id}`}>{l.title}</Link> },
          { key: "module", header: "Module" },
          { key: "text", header: "Text", render: (l) => (l.content.trim() ? "Yes" : <Badge variant="warning">Empty</Badge>) },
          { key: "video", header: "Video", render: (l) => (l.video_url ? "Yes" : "—") },
          { key: "files", header: "Files and links", render: (l) => l.resources.length || "—" },
          { key: "quiz", header: "Quiz questions", render: (l) => l.quiz?.questions.length || "—" },
          { key: "minutes", header: "Duration", render: (l) => formatMinutes(l.estimated_minutes) },
        ]} />
      </CardContent>
    </Card>
  );
}

export function LessonManagement() {
  return (
    <div className="ca-page-stack">
      <PageHeader eyebrow="Teaching" title="Lessons" description="Every lesson of a course at a glance. Open one to write text, add files or build a quiz." />
      <CoursePicker>{(course) => <LessonList key={course.id} courseId={course.id} />}</CoursePicker>
    </div>
  );
}
