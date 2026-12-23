/**
 * FILE: src/pages/admin/LabManagement.jsx
 * PURPOSE: Admin view of lab management (all labs, review, publish, running sessions).
 * CONNECTIONS: pages/shared/LabManagement.jsx; route /app/admin/labs.
 */
import { LabManagement as SharedLabManagement } from "../shared/LabManagement";

export function LabManagement() {
  return <SharedLabManagement role="admin" />;
}
