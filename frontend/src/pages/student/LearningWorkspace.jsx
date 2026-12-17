import { Link } from "react-router-dom";
import { ArrowLeft, Boxes } from "lucide-react";

import { Placeholder } from "../Placeholder";
import { Button } from "../../components/ui";

export function LearningWorkspace() {
  return (
    <Placeholder
      title="Learning Workspace"
      roleLabel="Student"
      modulePhase="Learning Workspace module"
      description="Your central workspace combining lesson content and the live browser terminal side-by-side."
      plannedCapabilities={[
        "Split-pane lesson and terminal layout",
        "Browser-based Linux terminal (xterm.js)",
        "Live container session per student",
        "Code / command snippets with copy",
        "Session heartbeat and idle timeout",
      ]}
    >
      <div style={{ display: "flex", gap: "12px", flexWrap: "wrap" }}>
        <Link to="/app/student/courses">
          <Button variant="outline" size="sm">
            <ArrowLeft size={14} /> Back to Courses
          </Button>
        </Link>
        <Link to="/app/labs/lab-net-01/workspace">
          <Button size="sm">
            <Boxes size={14} /> Preview Lab Workspace
          </Button>
        </Link>
      </div>
    </Placeholder>
  );
}
