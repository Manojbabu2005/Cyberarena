import { Link } from "react-router-dom";
import { ArrowRight, Network, TerminalSquare } from "lucide-react";

import { Placeholder } from "../Placeholder";
import { Badge, Button, Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "../../components/ui";
import { PREVIEW_PRACTICE_LABS } from "../../data/mockPreviewData";

export function PracticeLabs() {
  return (
    <Placeholder
      title="Practice Labs"
      roleLabel="Student"
      modulePhase="Virtual Labs module"
      description="Launch isolated practice labs, start, stop and reset containers safely."
      plannedCapabilities={[
        "Lab start / stop / reset lifecycle",
        "Docker-based isolated containers",
        "Resource limits and timeouts",
        "Lab task checklist and hints",
        "Per-lab results and grading",
      ]}
    >
      <div className="ca-grid ca-grid-2">
        {PREVIEW_PRACTICE_LABS.map((lab) => (
          <Card key={lab.id} interactive>
            <CardHeader stack>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <Badge variant="blue">{lab.category}</Badge>
                <Badge variant={lab.difficulty === "Beginner" ? "success" : "warning"}>
                  {lab.difficulty} · {lab.estimatedMinutes}m
                </Badge>
              </div>
              <CardTitle>{lab.title}</CardTitle>
              <CardDescription>{lab.summary}</CardDescription>
            </CardHeader>
            <CardContent>
              <span style={{ fontSize: "var(--ca-text-xs)", color: "var(--ca-text-muted)" }}>
                Preview lab route — container provisioning arrives in the Virtual Labs module.
              </span>
            </CardContent>
            <CardFooter>
              <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                <Link to={`/app/labs/${lab.id}`}>
                  <Button variant="outline" size="sm">
                    Details
                  </Button>
                </Link>
                <Link to={`/app/labs/${lab.id}/network`}>
                  <Button variant="ghost" size="sm">
                    <Network size={14} /> Network
                  </Button>
                </Link>
              </div>
              <Link to={`/app/labs/${lab.id}/workspace`}>
                <Button size="sm">
                  <TerminalSquare size={14} /> Open lab <ArrowRight size={14} />
                </Button>
              </Link>
            </CardFooter>
          </Card>
        ))}
      </div>
    </Placeholder>
  );
}
