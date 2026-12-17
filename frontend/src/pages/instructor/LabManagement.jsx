import { Placeholder } from "../Placeholder";

export function LabManagement() {
  return (
    <Placeholder
      title="Lab Management"
      roleLabel="Instructor"
      modulePhase="Virtual Labs module"
      description="Define lab objectives, tasks and grading for the labs you author."
      plannedCapabilities={[
        "Lab editor with objectives",
        "Task and hint authoring",
        "Auto-grade rules configuration",
        "Resource requirement preview",
        "Submit for admin approval",
      ]}
    />
  );
}