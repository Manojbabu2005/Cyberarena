import { Link, useParams } from "react-router-dom";
import { ArrowLeft, ArrowRight, TerminalSquare } from "lucide-react";

import { Placeholder } from "../Placeholder";
import { Button } from "../../components/ui";

export function CourseDetails() {
  const { id } = useParams();
  return (
    <Placeholder
      title={`Course Details${id ? ` · ${id}` : ""}`}
      roleLabel="Student"
      modulePhase="Courses module"
      description="Detailed course view with the lesson outline, labs, quizzes and your progress."
      plannedCapabilities={[
        "Lesson outline and navigation",
        "Embedded video and image lessons",
        "Inline quizzes with instant feedback",
        "Linked practice labs",
        "Progress and bookmarking",
      ]}
    >
      <div style={{ display: "flex", gap: "12px", flexWrap: "wrap" }}>
        <Link to="/app/student/courses">
          <Button variant="outline" size="sm">
            <ArrowLeft size={14} /> All Courses
          </Button>
        </Link>
        <Link to="/app/student/workspace">
          <Button size="sm">
            <TerminalSquare size={14} /> Open Learning Workspace <ArrowRight size={14} />
          </Button>
        </Link>
      </div>
    </Placeholder>
  );
}
