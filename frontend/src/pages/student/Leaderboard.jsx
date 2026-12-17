import { Placeholder } from "../Placeholder";

export function Leaderboard() {
  return (
    <Placeholder
      title="Leaderboard"
      roleLabel="Student"
      modulePhase="CTF & Scoring module"
      description="See how you rank against other learners by points and completed challenges."
      plannedCapabilities={[
        "Global and cohort rankings",
        "Points breakdown per challenge",
        "Streaks and weekly resets",
        "Anonymous privacy controls",
        "Exportable leaderboard data",
      ]}
    />
  );
}