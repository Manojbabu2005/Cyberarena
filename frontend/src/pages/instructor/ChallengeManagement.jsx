/**
 * FILE: src/pages/instructor/ChallengeManagement.jsx
 * PURPOSE: Instructor view of challenge management (own challenges, submit for review).
 * CONNECTIONS: pages/shared/ChallengeManagement.jsx; route /app/instructor/challenges.
 */
import { ChallengeManagement as SharedChallengeManagement } from "../shared/ChallengeManagement";

export function ChallengeManagement() {
  return <SharedChallengeManagement role="instructor" />;
}
