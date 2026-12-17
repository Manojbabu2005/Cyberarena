import { Link, useParams } from "react-router-dom";
import { ArrowLeft, TerminalSquare, Trophy } from "lucide-react";

import { Placeholder } from "../Placeholder";
import { Button } from "../../components/ui";

export function NetworkView() {
  const { id } = useParams();
  const labId = id || "lab-net-01";
  return (
    <Placeholder
      title={`Network View · ${labId}`}
      roleLabel="Student"
      modulePhase="Virtual Labs module"
      description="A visual topology of the lab network so you understand how hosts and services connect."
      plannedCapabilities={[
        "Interactive network topology diagram",
        "Host and service status indicators",
        "Firewall and segmentation view",
        "Click-to-open terminal per host",
        "Read-only network capture view",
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
            <TerminalSquare size={14} /> Open Lab Workspace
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
