import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Network, TerminalSquare } from "lucide-react";

import { Placeholder } from "../Placeholder";
import { Button } from "../../components/ui";

export function LabResults() {
  const { id } = useParams();
  const labId = id || "lab-net-01";
  return (
    <Placeholder
      title={`Lab Results · ${labId}`}
      roleLabel="Student"
      modulePhase="Virtual Labs module"
      description="See how you performed on each lab task with detailed grading and feedback."
      plannedCapabilities={[
        "Per-task pass / fail grading",
        "Auto-graded objective checks",
        "Manual instructor feedback",
        "Attempts and time tracking",
        "Exportable results report",
      ]}
    >
      <div style={{ display: "flex", gap: "12px", flexWrap: "wrap" }}>
        <Link to={`/app/labs/${labId}`}>
          <Button variant="outline" size="sm">
            <ArrowLeft size={14} /> Lab Details
          </Button>
        </Link>
        <Link to={`/app/labs/${labId}/workspace`}>
          <Button size="sm">
            <TerminalSquare size={14} /> Back to Workspace
          </Button>
        </Link>
        <Link to={`/app/labs/${labId}/network`}>
          <Button variant="outline" size="sm">
            <Network size={14} /> Network View
          </Button>
        </Link>
      </div>
    </Placeholder>
  );
}
