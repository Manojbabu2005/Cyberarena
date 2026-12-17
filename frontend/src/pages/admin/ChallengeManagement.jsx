import { Placeholder } from "../Placeholder";

export function ChallengeManagement() {
  return (
    <Placeholder
      title="Challenge Management"
      roleLabel="Admin"
      modulePhase="CTF module"
      description="Approve and moderate CTF challenges, flags and scoring rules."
      plannedCapabilities={[
        "Challenge catalogue and status",
        "Flag validation and scoring config",
        "Approval workflow for new challenges",
        "Difficulty and category management",
        "Anti-cheat monitoring",
      ]}
    />
  );
}