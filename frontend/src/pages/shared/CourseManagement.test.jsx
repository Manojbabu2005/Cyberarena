/**
 * FILE: src/pages/shared/CourseManagement.test.jsx
 * PURPOSE: Tests for the course editor used by instructors and admins.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

vi.mock("../../services/manageService", async (importOriginal) => {
  const original = await importOriginal();
  return { ...original, manageCourses: Object.fromEntries(Object.keys(original.manageCourses).map((k) => [k, vi.fn()])) };
});

import { manageCourses } from "../../services/manageService";
import { adminUser, renderWithProviders } from "../../test/utils";
import { CourseManagement } from "./CourseManagement";

const instructor = { id: 7, email: "i@example.com", full_name: "Ivy", roles: ["instructor"], primary_role: "instructor" };
const lesson = (id, title, extra = {}) => ({ id, title, content: "Hello", video_url: null, estimated_minutes: 5, resources: [], quiz: null, ...extra });
const COURSE = {
  id: 4, slug: "linux", title: "Linux", summary: "", description: "", prerequisites: "", difficulty: "beginner", category_id: null, category: null,
  instructor_id: 7, instructor: { id: 7, full_name: "Ivy" }, fixed_minutes: 0, estimated_minutes: 10, cover_image_url: null, status: "draft", approvals: [],
  modules: [{ id: 1, title: "Start", lessons: [lesson(10, "First"), lesson(11, "Second")] }, { id: 2, title: "More", lessons: [] }],
};
const show = (role, route) => renderWithProviders(<CourseManagement role={role} />, {
  preloadedState: { auth: { user: role === "admin" ? adminUser : instructor, status: "authenticated", error: null } }, route,
});

describe("CourseManagement", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    manageCourses.options.mockResolvedValue({ categories: [{ id: 3, name: "Linux", slug: "linux" }], instructors: [{ id: 7, full_name: "Ivy" }, { id: 8, full_name: "Ian" }] });
    manageCourses.get.mockResolvedValue(COURSE);
  });

  it("creates a course and continues with its lessons", async () => {
    manageCourses.create.mockResolvedValue({ ...COURSE, modules: [] });
    show("instructor", "/?edit=new");
    await userEvent.type(await screen.findByLabelText(/^Title/), "Linux");
    await userEvent.selectOptions(screen.getByLabelText("Category"), "3");
    expect(screen.queryByLabelText("Instructor")).not.toBeInTheDocument(); // admins only
    await userEvent.click(screen.getByRole("button", { name: "Create course" }));
    expect(manageCourses.create).toHaveBeenCalledWith(expect.objectContaining({ title: "Linux", category_id: 3 }));
    expect(manageCourses.create.mock.calls[0][0]).not.toHaveProperty("instructor_id");
    expect(await screen.findByRole("button", { name: "Add module" })).toBeInTheDocument();
  });

  it("changes the order and asks before deleting", async () => {
    manageCourses.setStructure.mockResolvedValue(COURSE);
    manageCourses.removeLesson.mockResolvedValue({});
    show("instructor", "/?edit=4&tab=content");
    await userEvent.click(await screen.findByRole("button", { name: "Move lesson Second down" }));
    expect(manageCourses.setStructure).toHaveBeenCalledWith(4, [{ id: 1, lesson_ids: [10] }, { id: 2, lesson_ids: [11] }]);
    const remove = screen.getByRole("button", { name: "Delete lesson First" });
    await userEvent.click(remove);
    expect(manageCourses.removeLesson).not.toHaveBeenCalled();
    await userEvent.click(remove);
    expect(manageCourses.removeLesson).toHaveBeenCalledWith(10);
  });

  it("saves a lesson, warns about unsaved text and previews Markdown safely", async () => {
    manageCourses.updateLesson.mockResolvedValue(COURSE);
    show("instructor", "/?edit=4&tab=content&lesson=10");
    const text = await screen.findByRole("textbox", { name: "Text" });
    fireEvent.change(text, { target: { value: "# Title\n<img src=x onerror=alert(1)>" } });
    await userEvent.click(screen.getByRole("button", { name: "Preview" }));
    expect(screen.getByRole("heading", { name: "Title" })).toBeInTheDocument();
    expect(document.querySelector("img")).toBeNull();
    await userEvent.click(screen.getByRole("button", { name: "All lessons" }));
    const dialog = screen.getByRole("dialog", { name: "Discard unsaved changes?" });
    await userEvent.click(within(dialog).getByRole("button", { name: "Keep editing" }));
    await userEvent.click(screen.getByRole("button", { name: "Save lesson" }));
    expect(manageCourses.updateLesson).toHaveBeenCalledWith(10, expect.objectContaining({ content: "# Title\n<img src=x onerror=alert(1)>", video_url: null }));
    await userEvent.click(screen.getByRole("button", { name: "All lessons" }));
    expect(await screen.findByRole("button", { name: "Add module" })).toBeInTheDocument();
  });

  it("uploads a file without losing the text being typed", async () => {
    manageCourses.uploadFile.mockResolvedValue({});
    show("instructor", "/?edit=4&tab=content&lesson=10");
    const text = await screen.findByRole("textbox", { name: "Text" });
    fireEvent.change(text, { target: { value: "Unsaved words" } });
    manageCourses.get.mockResolvedValue({ ...COURSE, modules: [{ ...COURSE.modules[0], lessons: [lesson(10, "First", { resources: [{ id: 1, title: "map.png", url: "/api/v1/media/content/a.png", resource_type: "image" }] })] }] });
    const file = new File(["x"], "map.png", { type: "image/png" });
    await userEvent.upload(screen.getByLabelText("Upload a file"), file);
    expect(manageCourses.uploadFile).toHaveBeenCalledWith(10, file);
    await userEvent.click(await screen.findByRole("button", { name: "Insert map.png into the text" }));
    expect(screen.getByRole("textbox", { name: "Text" }).value).toContain("![map.png](/api/v1/media/content/a.png)");
    expect(screen.getByRole("textbox", { name: "Text" }).value).toContain("Unsaved words");
  });

  it("builds a quiz and shows the server's message at the question", async () => {
    manageCourses.saveQuiz.mockRejectedValueOnce({ message: "Validation failed.", details: { questions: { 0: ["Mark exactly one option as correct."] } } });
    show("instructor", "/?edit=4&tab=content&lesson=10");
    await userEvent.click(await screen.findByRole("button", { name: "Add a quiz" }));
    await userEvent.type(screen.getByLabelText("Question"), "Root user id?");
    await userEvent.type(screen.getByLabelText("Option 1 of question 1"), "0");
    await userEvent.type(screen.getByLabelText("Option 2 of question 1"), "1");
    await userEvent.click(screen.getByRole("button", { name: "Save quiz" }));
    expect(await screen.findByText("Mark exactly one option as correct.")).toBeInTheDocument();
    manageCourses.saveQuiz.mockResolvedValue({});
    await userEvent.click(screen.getByRole("button", { name: "Save quiz" }));
    expect(await screen.findByText("Quiz saved.")).toBeInTheDocument();
    expect(manageCourses.saveQuiz.mock.calls[1][1].questions[0].options).toEqual([{ text: "0", is_correct: true }, { text: "1", is_correct: false }]);
  });

  it("locks a submitted course for instructors, while admins can decide", async () => {
    const pending = { ...COURSE, status: "pending_review", approvals: [{ action: "submitted", actor: "Ivy", note: "ready", created_at: new Date().toISOString() }] };
    manageCourses.get.mockResolvedValue(pending);
    const { unmount } = show("instructor", "/?edit=4");
    expect(await screen.findByLabelText(/^Title/)).toBeDisabled();
    expect(screen.queryByRole("button", { name: "Approve and publish" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Submit for review" })).not.toBeInTheDocument();
    unmount();

    manageCourses.review.mockRejectedValueOnce({ message: "Validation failed.", details: { note: ["Explain why the course was rejected."] } });
    manageCourses.review.mockResolvedValue({ ...pending, status: "published" });
    show("admin", "/?edit=4");
    await userEvent.click(await screen.findByRole("button", { name: "Request changes" }));
    expect(await screen.findByText("Explain why the course was rejected.")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Approve and publish" }));
    await waitFor(() => expect(manageCourses.review).toHaveBeenLastCalledWith(4, "approve", ""));
    expect(await screen.findByRole("button", { name: "Unpublish" })).toBeInTheDocument();
    expect(screen.getByLabelText("Instructor")).toHaveValue("7");
  });
});
