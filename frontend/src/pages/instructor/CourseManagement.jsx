import { Placeholder } from "../Placeholder";

export function CourseManagement() {
  return (
    <Placeholder
      title="Course Management"
      roleLabel="Instructor"
      modulePhase="Content authoring module"
      description="Create and manage your own courses and their structure."
      plannedCapabilities={[
        "Create and edit courses",
        "Organise modules and lessons",
        "Add text, image and video content",
        "Draft / submit for approval workflow",
        "Course analytics",
      ]}
    />
  );
}