import { Placeholder } from "../Placeholder";

export function CourseManagement() {
  return (
    <Placeholder
      title="Course Management"
      roleLabel="Admin"
      modulePhase="Courses module"
      description="Review, approve and manage all courses created by instructors."
      plannedCapabilities={[
        "Course list with status",
        "Approval workflow for new courses",
        "Edit and archive courses",
        "Assign instructors and paths",
        "Content moderation tools",
      ]}
    />
  );
}