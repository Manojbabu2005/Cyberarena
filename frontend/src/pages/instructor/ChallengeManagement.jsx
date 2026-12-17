import { Placeholder } from "../Placeholder";

export function ChallengeManagement() {
  return (
    <Placeholder
      title="Challenge Management"
      roleLabel="Instructor"
      modulePhase="CTF module"
      description="Author CTF challenges, define flags and set difficulty."
      plannedCapabilities={[
        "Challenge editor with description",
        "Flag configuration and validation",
        "Difficulty and category settings",
        "Hints and scoring",
        "Submit for admin approval",
      ]}
    />
  );
}