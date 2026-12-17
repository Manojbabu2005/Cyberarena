import { Placeholder } from "../Placeholder";

export function UserManagement() {
  return (
    <Placeholder
      title="User Management"
      roleLabel="Admin"
      modulePhase="Auth & RBAC module"
      description="Manage user accounts, assign roles, and control access across the platform."
      plannedCapabilities={[
        "User search, filter and pagination",
        "Assign Instructor / Admin roles",
        "Activate, suspend and delete accounts",
        "Role-based access enforcement",
        "Audit log of admin actions",
      ]}
    />
  );
}