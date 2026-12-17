import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";

import { Placeholder } from "../Placeholder";
import { Badge, Button, Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "../../components/ui";
import { PREVIEW_COURSES } from "../../data/mockPreviewData";

export function StudentCourses() {
  return (
    <Placeholder
      title="My Courses"
      roleLabel="Student"
      modulePhase="Courses module"
      description="Browse and access the courses available to you, with progress per course."
      plannedCapabilities={[
        "Course catalog with search and filters",
        "Enrolment and course progress",
        "Lesson content (text, image, video)",
        "Quizzes and assessments",
        "Course completion tracking",
      ]}
    >
      <div className="ca-grid ca-grid-2">
        {PREVIEW_COURSES.map((course) => (
          <Card key={course.id} interactive>
            <CardHeader stack>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <Badge variant={course.level === "Beginner" ? "success" : "warning"}>
                  {course.level}
                </Badge>
                <span style={{ fontSize: "var(--ca-text-xs)", color: "var(--ca-text-muted)" }}>
                  {course.lessons} lessons · {course.labs} labs
                </span>
              </div>
              <CardTitle>{course.title}</CardTitle>
              <CardDescription>Path: {course.path}</CardDescription>
            </CardHeader>
            <CardContent>
              <span style={{ fontSize: "var(--ca-text-xs)", color: "var(--ca-text-muted)" }}>
                Preview item — live enrolment arrives in the Courses module.
              </span>
            </CardContent>
            <CardFooter>
              <Link to={`/app/student/courses/${course.id}`}>
                <Button variant="outline" size="sm">
                  Course details
                </Button>
              </Link>
              <Link to="/app/student/workspace">
                <Button size="sm">
                  Open workspace <ArrowRight size={14} />
                </Button>
              </Link>
            </CardFooter>
          </Card>
        ))}
      </div>
    </Placeholder>
  );
}
