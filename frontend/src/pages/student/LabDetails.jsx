import { Link, useParams } from "react-router-dom";
import { ArrowRight, Network, TerminalSquare, Trophy } from "lucide-react";

import { Placeholder } from "../Placeholder";
import { Button } from "../../components/ui";

export function LabDetails() {
  const { id } = useParams();
  const labId = id || "lab-net-01";
  return (
    <Placeholder
      title={`Lab Details · ${labId}`}
      roleLabel="Student"
      modulePhase="Virtual Labs module"
      description="Overview of a specific lab: objectives, tasks, resources and launch controls."
      plannedCapabilities={[
        "Lab objectives and learning outcomes",
        "Task checklist and hints",
        "Resource requirements preview",
        "Launch / start lab action",
        "Security and timeout warnings",
      ]}
    >
      <div style={{ display: "flex", gap: "12px", flexWrap: "wrap" }}>
        <Link to={`/app/labs/${labId}/workspace`}>
          <Button size="sm">
            <TerminalSquare size={14} /> Open Lab Workspace <ArrowRight size={14} />
          </Button>
        </Link>
        <Link to={`/app/labs/${labId}/network`}>
          <Button variant="outline" size="sm">
            <Network size={14} /> Network View
          </Button>
        </Link>
        <Link to={`/app/labs/${labId}/results`}>
          <Button variant="outline" size="sm">
            <Trophy size={14} /> Lab Results
          </Button>
        </Link>
      </div>
    </Placeholder>
  );
}
