import { Placeholder } from "../Placeholder";

export function Achievements() {
  return (
    <Placeholder
      title="Achievements"
      roleLabel="Student"
      modulePhase="Gamification module"
      description="Track badges and milestones you earn as you complete courses, labs and challenges."
      plannedCapabilities={[
        "Badge catalog and unlock rules",
        "Progress toward next achievement",
        "Earned vs locked badges",
        "Shareable achievement cards",
        "Instructor-issued badges",
      ]}
    />
  );
}