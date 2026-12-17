import { Placeholder } from "../Placeholder";

export function LabManagement() {
  return (
    <Placeholder
      title="Lab Management"
      roleLabel="Admin"
      modulePhase="Virtual Labs module"
      description="Approve and manage the virtual lab catalogue and its resource usage."
      plannedCapabilities={[
        "Lab catalogue and status",
        "Approval workflow for new labs",
        "Resource quota and limits",
        "Container image management",
        "Usage and cost reporting",
      ]}
    />
  );
}