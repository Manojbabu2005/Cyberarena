/**
 * FILE: src/pages/student/CourseDetails.test.jsx
 * PURPOSE: Tests for the course page: syllabus, enrolment, progress.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route } from "react-router-dom";

vi.mock("../../services/learningService", async (importOriginal) => ({
  ...(await importOriginal()),
  catalog: { course: vi.fn() },
  learning: { enroll: vi.fn() },
}));

import { catalog, learning } from "../../services/learningService";
import { CourseDetails } from "./CourseDetails";
import { renderWithProviders, studentUser } from "../../test/utils";

const COURSE = {
  id: 1, slug: "linux", title: "Linux Fundamentals", summary: "Learn the shell", description: "About", prerequisites: "None",
  difficulty: "beginner", category: { slug: "linux", name: "Linux" }, instructor: { id: 3, full_name: "Ivy" },
  module_count: 1, lesson_count: 1, quiz_count: 0, estimated_minutes: 10, learning_paths: [],
  syllabus: [{ id: 1, title: "Basics", lessons: [{ id: 5, title: "What is a shell?", estimated_minutes: 5, has_quiz: false, has_video: false, completed: false }] }],
  enrollment: null,
};

const routes = (
  <>
    <Route path="/login" element={<div>login page</div>} />
    <Route path="/app/student/learn/linux" element={<div>workspace</div>} />
  </>
);

describe("CourseDetails", () => {
  beforeEach(() => vi.clearAllMocks());

  it("sends anonymous visitors to login when they enrol", async () => {
    catalog.course.mockResolvedValue(COURSE);
    renderWithProviders(<CourseDetails area="public" />, {
      route: "/courses/linux", path: "/courses/:slug", extraRoutes: routes,
      preloadedState: { auth: { user: null, status: "anonymous", error: null } },
    });
    expect(await screen.findByRole("heading", { name: "Linux Fundamentals" })).toBeInTheDocument();
    expect(screen.getByText("What is a shell?")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /log in to enrol/i }));
    expect(await screen.findByText("login page")).toBeInTheDocument();
    expect(learning.enroll).not.toHaveBeenCalled();
  });

  it("enrols a logged-in student and opens the workspace", async () => {
    catalog.course.mockResolvedValue(COURSE);
    learning.enroll.mockResolvedValue({ created: true });
    renderWithProviders(<CourseDetails area="app" />, {
      route: "/app/student/courses/linux", path: "/app/student/courses/:slug", extraRoutes: routes,
      preloadedState: { auth: { user: studentUser, status: "authenticated", error: null } },
    });
    await userEvent.click(await screen.findByRole("button", { name: /enrol for free/i }));
    expect(learning.enroll).toHaveBeenCalledWith("linux");
    expect(await screen.findByText("workspace")).toBeInTheDocument();
  });

  it("shows progress and a continue button when enrolled", async () => {
    catalog.course.mockResolvedValue({
      ...COURSE,
      enrollment: { progress_percent: 50, completed: false, completed_lessons: 1, total_lessons: 2, resume_lesson_id: 5, completed_lesson_ids: [5] },
    });
    renderWithProviders(<CourseDetails area="app" />, {
      route: "/app/student/courses/linux", path: "/app/student/courses/:slug",
      preloadedState: { auth: { user: studentUser, status: "authenticated", error: null } },
    });
    expect(await screen.findByRole("button", { name: /continue learning/i })).toBeInTheDocument();
    expect(screen.getByRole("progressbar", { name: "Course progress" })).toHaveAttribute("aria-valuenow", "50");
  });

  it("shows a not-found state for unknown courses", async () => {
    catalog.course.mockRejectedValue({ status: 404, code: "not_found", message: "Course not found." });
    renderWithProviders(<CourseDetails area="public" />, { route: "/courses/nope", path: "/courses/:slug" });
    expect(await screen.findByText("Course not found")).toBeInTheDocument();
  });
});
