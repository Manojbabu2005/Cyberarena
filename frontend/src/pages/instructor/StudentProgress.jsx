import { Placeholder } from "../Placeholder";

export function StudentProgress() {
  return (
    <Placeholder
      title="Student Progress"
      roleLabel="Instructor"
      modulePhase="Analytics module"
      description="Understand how individual learners are progressing through your content."
      plannedCapabilities={[
        "Per-student progress dashboards",
        "Course completion metrics",
        "Quiz and lab performance",
        "At-risk student detection",
        "Cohort comparison views",
      ]}
    />
  );
}