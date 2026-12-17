import { Placeholder } from "../Placeholder";

export function MyProfile() {
  return (
    <Placeholder
      title="My Profile"
      roleLabel="Student"
      modulePhase="Users & Profile module"
      description="View and edit your public profile, bio, avatar and learning summary."
      plannedCapabilities={[
        "Profile editing (name, bio, avatar)",
        "Public learning summary",
        "Privacy controls",
        "Account security settings",
        "Activity history",
      ]}
    />
  );
}