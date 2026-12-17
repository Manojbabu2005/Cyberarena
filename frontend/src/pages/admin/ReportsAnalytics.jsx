import { Placeholder } from "../Placeholder";

export function ReportsAnalytics() {
  return (
    <Placeholder
      title="Reports & Analytics"
      roleLabel="Admin"
      modulePhase="Analytics module"
      description="Aggregated platform analytics for growth, engagement and platform health."
      plannedCapabilities={[
        "User growth and retention charts",
        "Course and path engagement",
        "Lab usage and resource analytics",
        "CTF participation and scoring",
        "Exportable CSV/PDF reports",
      ]}
    />
  );
}