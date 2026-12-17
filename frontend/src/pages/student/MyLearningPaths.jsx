import { Placeholder } from "../Placeholder";

export function MyLearningPaths() {
  return (
    <Placeholder
      title="My Learning Paths"
      roleLabel="Student"
      modulePhase="Learning Paths module"
      description="View your enrolled learning paths, prerequisites and completion progress."
      plannedCapabilities={[
        "Enrolment and unenrolment",
        "Path prerequisite gating",
        "Per-path module progress tracking",
        "Completion certificates",
        "Recommended next paths",
      ]}
    />
  );
}