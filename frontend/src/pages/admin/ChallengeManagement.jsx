/**
 * FILE: src/pages/admin/ChallengeManagement.jsx
 * PURPOSE: Admin view of challenge management (all challenges, review, publish).
 * CONNECTIONS: pages/shared/ChallengeManagement.jsx; route /app/admin/challenges.
 */
import { ChallengeManagement as SharedChallengeManagement } from "../shared/ChallengeManagement";

export function ChallengeManagement() {
  return <SharedChallengeManagement role="admin" />;
}
