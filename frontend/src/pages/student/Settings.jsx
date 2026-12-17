import { Placeholder } from "../Placeholder";

export function Settings() {
  return (
    <Placeholder
      title="Settings"
      roleLabel="Student"
      modulePhase="Account & Preferences module"
      description="Manage notifications, preferences, security and connected sessions."
      plannedCapabilities={[
        "Notification preferences",
        "Theme and accessibility options",
        "Password change",
        "Session management",
        "Data export and deletion",
      ]}
    />
  );
}