import { Placeholder } from "../Placeholder";

export function CtfChallenges() {
  return (
    <Placeholder
      title="CTF Challenges"
      roleLabel="Student"
      modulePhase="CTF module"
      description="Attempt capture-the-flag challenges, submit flags and earn points."
      plannedCapabilities={[
        "Curated CTF challenge library",
        "Flag submission with validation",
        "Points and scoring rules",
        "Global and cohort leaderboards",
        "Anti-cheat and rate limiting",
      ]}
    />
  );
}