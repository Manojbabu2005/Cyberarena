import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useDispatch } from "react-redux";
import { Network, Play, RotateCcw, ShieldAlert, Square, Trophy } from "lucide-react";

import { Placeholder } from "../Placeholder";
import { Badge, Button, Card, CardContent, CardDescription, CardHeader, CardTitle, Modal } from "../../components/ui";
import { pushToast } from "../../store/slices/uiSlice";

export function LabWorkspace() {
  const { id } = useParams();
  const labId = id || "lab-net-01";
  const dispatch = useDispatch();
  const [confirmResetOpen, setConfirmResetOpen] = useState(false);

  const notifyPreview = (title, message) => {
    dispatch(pushToast({ title, message, variant: "info" }));
  };

  return (
    <Placeholder
      title={`Lab Workspace · ${labId}`}
      roleLabel="Student"
      modulePhase="Virtual Labs module"
      description="Live browser terminal and task panel for working inside the isolated lab."
      plannedCapabilities={[
        "Live Linux terminal (xterm.js)",
        "Real-time task status panel",
        "Start / stop / reset controls",
        "Session idle timeout",
        "Strong isolation and resource limits",
      ]}
    >
      <Card>
        <CardHeader>
          <div>
            <CardTitle>Scoped Dark Terminal Interface (UI Preview)</CardTitle>
            <CardDescription>
              Demonstrates the dark terminal surface inside the light-theme CyberArena shell.
            </CardDescription>
          </div>
          <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
            <Button
              size="sm"
              onClick={() =>
                notifyPreview("Preview action", "Container start API arrives in the Virtual Labs module.")
              }
            >
              <Play size={14} /> Start
            </Button>
            <Button
              variant="secondary"
              size="sm"
              onClick={() =>
                notifyPreview("Preview action", "Container stop API arrives in the Virtual Labs module.")
              }
            >
              <Square size={14} /> Stop
            </Button>
            <Button variant="outline" size="sm" onClick={() => setConfirmResetOpen(true)}>
              <RotateCcw size={14} /> Reset
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          <div
            style={{
              backgroundColor: "var(--ca-terminal-bg)",
              border: "1px solid var(--ca-terminal-border)",
              borderRadius: "var(--ca-radius-md)",
              overflow: "hidden",
              fontFamily: "var(--ca-font-mono)",
              fontSize: "var(--ca-text-sm)",
              color: "var(--ca-terminal-text)",
            }}
          >
            <div
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                padding: "10px 14px",
                backgroundColor: "var(--ca-terminal-header)",
                borderBottom: "1px solid var(--ca-terminal-border)",
                fontSize: "var(--ca-text-xs)",
              }}
            >
              <span>sandbox@cyberarena:{labId} (static preview)</span>
              <Badge variant="warning">xterm.js deferred to Module 4</Badge>
            </div>
            <div style={{ padding: "16px", lineHeight: 1.7 }}>
              <div>
                <span style={{ color: "var(--ca-terminal-prompt)" }}>student@lab-env:~$</span>{" "}
                ip addr show eth0
              </div>
              <div style={{ color: "var(--ca-terminal-success)" }}>
                inet 10.10.24.12/24 brd 10.10.24.255 scope global eth0
              </div>
              <div style={{ marginTop: "8px" }}>
                <span style={{ color: "var(--ca-terminal-prompt)" }}>student@lab-env:~$</span>{" "}
                # Interactive WebSocket shell will attach here in the Virtual Labs module
              </div>
            </div>
          </div>

          <div style={{ display: "flex", gap: "10px", marginTop: "16px", flexWrap: "wrap" }}>
            <Link to={`/app/labs/${labId}`}>
              <Button variant="ghost" size="sm">
                <ShieldAlert size={14} /> Lab Details
              </Button>
            </Link>
            <Link to={`/app/labs/${labId}/network`}>
              <Button variant="ghost" size="sm">
                <Network size={14} /> Network View
              </Button>
            </Link>
            <Link to={`/app/labs/${labId}/results`}>
              <Button variant="ghost" size="sm">
                <Trophy size={14} /> Lab Results
              </Button>
            </Link>
          </div>
        </CardContent>
      </Card>

      <Modal
        open={confirmResetOpen}
        onClose={() => setConfirmResetOpen(false)}
        title="Reset Lab Environment (Preview)"
        footer={
          <>
            <Button variant="secondary" size="sm" onClick={() => setConfirmResetOpen(false)}>
              Cancel
            </Button>
            <Button
              variant="danger"
              size="sm"
              onClick={() => {
                setConfirmResetOpen(false);
                notifyPreview(
                  "Reset preview",
                  "Real container reset and state cleanup will be handled by the Virtual Labs module."
                );
              }}
            >
              Confirm Reset
            </Button>
          </>
        }
      >
        Resetting a lab will destroy the active isolated container and restore its clean snapshot
        once Docker orchestration is enabled in Module 4.
      </Modal>
    </Placeholder>
  );
}
