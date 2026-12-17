import { Placeholder } from "../Placeholder";

export function LessonManagement() {
  return (
    <Placeholder
      title="Lesson Management"
      roleLabel="Instructor"
      modulePhase="Content authoring module"
      description="Build rich lessons with text, images, video and inline quizzes."
      plannedCapabilities={[
        "Rich text lesson editor",
        "Embedded images and video",
        "Inline quiz and assessment builder",
        "Ordering and prerequisites",
        "Lesson preview as a student",
      ]}
    />
  );
}