/**
 * FILE: src/pages/instructor/LabManagement.jsx
 * PURPOSE: Instructor view of lab management (own labs, submit for review).
 * CONNECTIONS: pages/shared/LabManagement.jsx; route /app/instructor/labs.
 */
import { LabManagement as SharedLabManagement } from "../shared/LabManagement";

export function LabManagement() {
  return <SharedLabManagement role="instructor" />;
}
