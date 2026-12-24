/** Admin and instructor overview pages, reports and user management (Phase 7). */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

vi.mock("../../services/manageService", async (importOriginal) => {
  const original = await importOriginal();
  const mocked = (group) => Object.fromEntries(Object.keys(group).map((k) => [k, vi.fn()]));
  return { ...original, analytics: mocked(original.analytics), manageCourses: mocked(original.manageCourses), managePaths: mocked(original.managePaths), saveBlob: vi.fn() };
});
vi.mock("../../services/adminService", () => ({ adminService: { listUsers: vi.fn(), getUser: vi.fn(), setRoles: vi.fn(), setActive: vi.fn(), listAuditLogs: vi.fn() } }));

import { adminService } from "../../services/adminService";
import { analytics, manageCourses, managePaths, saveBlob } from "../../services/manageService";
import { adminUser, renderWithProviders, studentUser } from "../../test/utils";
import { InstructorDashboard } from "../instructor/Dashboard";
import { StudentProgress } from "../instructor/StudentProgress";
import { CourseManagement } from "./CourseManagement";
import { AdminDashboard } from "./Dashboard";
import { ReportsAnalytics } from "./ReportsAnalytics";
import { UserManagement } from "./UserManagement";

const state = { preloadedState: { auth: { user: adminUser, status: "authenticated", error: null } } };
const days = [{ date: "2026-12-23", count: 0 }, { date: "2026-12-24", count: 2 }];

describe("dashboards", () => {
  beforeEach(() => vi.resetAllMocks());

  it("shows real admin numbers, the review queue and reloads for another period", async () => {
    analytics.admin.mockResolvedValue({
      totals: { users: 41, new_users: 2, active_learners: 9, instructors: 3, published_courses: 6, enrollments: 50, active_labs: 1, challenges_solved: 12 },
      registrations: days, activity: days, activity_by_type: { lessons: 1, quizzes: 1, flags: 0, labs: 0 }, recent_users: [],
      recent_activity: [{ id: 1, action: "auth.login", actor: "Ada", created_at: new Date().toISOString() }],
      review_queue: [{ type: "lab", id: 3, title: "New lab", status: "pending_review", author: "Ivy", note: "please", since: null, link: "/app/admin/labs?edit=3" }],
    });
    renderWithProviders(<AdminDashboard />, state);
    expect(await screen.findByText("41")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "New lab" })).toHaveAttribute("href", "/app/admin/labs?edit=3");
    await userEvent.selectOptions(screen.getByLabelText("Period"), "90");
    await waitFor(() => expect(analytics.admin).toHaveBeenLastCalledWith(90));
  });

  it("shows a dash, not 0 %, when an instructor has no data", async () => {
    analytics.instructor.mockResolvedValue({
      totals: { courses: 0, published_courses: 0, learners: 0, enrollments: 0, completions: 0, completion_rate: null, average_progress: null },
      enrollment_trend: [{ date: "2026-12-24", count: 0 }], courses: [], labs: [], challenges: [], in_review: [],
    });
    renderWithProviders(<InstructorDashboard />, state);
    expect(await screen.findAllByText("—")).toHaveLength(2);
    expect(screen.getByRole("link", { name: "New course" })).toBeInTheDocument();
  });

  it("opens a learner's lesson-by-lesson progress", async () => {
    manageCourses.list.mockResolvedValue([{ id: 4, title: "Linux" }, { id: 5, title: "Networks" }]);
    analytics.course.mockReturnValue(new Promise(() => {}));
    analytics.learners.mockResolvedValue({
      items: [{ id: 9, full_name: "Bob", status: "needs_attention", completed_lessons: 1, total_lessons: 4, progress_percent: 25, quiz_average: null, last_activity_at: null }],
      summary: { needs_attention: 1, not_started: 0, in_progress: 0, completed: 0 }, inactive_days: 14, pagination: { page: 1, pages: 1, total: 1 },
    });
    analytics.learner.mockResolvedValue({ status: "needs_attention", enrolled_at: null, last_activity_at: null, lessons: [{ id: 1, title: "Intro", completed_at: null, has_quiz: true, quiz_attempts: 2, quiz_best: 50 }] });
    renderWithProviders(<StudentProgress />, { ...state, route: "/?course=5" });
    await userEvent.click(await screen.findByRole("button", { name: "Bob" }));
    expect(analytics.learner).toHaveBeenCalledWith(5, 9);
    expect(await within(screen.getByRole("dialog")).findByText("50% best of 2")).toBeInTheDocument();
  });
});

describe("reports", () => {
  beforeEach(() => vi.resetAllMocks());

  it("shows a report and downloads it", async () => {
    const blob = new Blob(["x"]);
    analytics.report.mockResolvedValue({ name: "students", title: "Student performance", columns: [{ key: "name", label: "Student" }, { key: "quiz_average", label: "Quiz average %" }],
      rows: [{ name: "Sam", quiz_average: null }], total: 1, generated_at: "2026-12-24T10:00:00+00:00" });
    analytics.reportCsv.mockResolvedValue(blob);
    renderWithProviders(<ReportsAnalytics />, { ...state, route: "/?report=students" });
    expect(await screen.findByRole("cell", { name: "—" })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Download CSV" }));
    await waitFor(() => expect(saveBlob).toHaveBeenCalledWith(blob, "cyberarena-students-2026-12-24.csv"));
  });
});

describe("course administration", () => {
  beforeEach(() => vi.resetAllMocks());

  it("saves the courses of a learning path in order", async () => {
    const path = { id: 2, title: "Beginner path", summary: "", description: "", difficulty: "beginner", category_id: null, status: "draft", courses: [{ id: 4, title: "Linux", status: "published" }, { id: 5, title: "Networks", status: "published" }] };
    managePaths.list.mockResolvedValue([path]);
    manageCourses.options.mockResolvedValue({ categories: [], instructors: [] });
    manageCourses.list.mockResolvedValue(path.courses);
    managePaths.update.mockResolvedValue(path);
    managePaths.setCourses.mockResolvedValue(path);
    renderWithProviders(<CourseManagement />, { ...state, route: "/?view=paths" });
    await userEvent.click(await screen.findByRole("button", { name: "Beginner path" }));
    await userEvent.click(screen.getByRole("button", { name: "Move Networks up" }));
    await userEvent.click(screen.getByRole("button", { name: "Save path" }));
    await waitFor(() => expect(managePaths.setCourses).toHaveBeenCalledWith(2, [5, 4]));
  });

  it("explains why a category cannot be deleted", async () => {
    manageCourses.options.mockResolvedValue({ categories: [{ id: 1, name: "Linux" }], instructors: [] });
    managePaths.removeCategory.mockRejectedValue({ message: "Courses or learning paths still use this category." });
    renderWithProviders(<CourseManagement />, { ...state, route: "/?view=categories" });
    const button = await screen.findByRole("button", { name: "Delete category Linux" });
    await userEvent.dblClick(button);
    expect(await screen.findByText(/still use this category/)).toBeInTheDocument();
  });
});

describe("user management", () => {
  beforeEach(() => vi.resetAllMocks());

  it("changes roles and shows a refusal from the server", async () => {
    const user = { ...studentUser, is_active: true, email_verified: true, created_at: null, last_login_at: null };
    adminService.listUsers.mockResolvedValue({ items: [user], pagination: { page: 1, pages: 1, total: 1 } });
    adminService.getUser.mockResolvedValue({ user, history: [] });
    adminService.setRoles.mockResolvedValue(user);
    adminService.setActive.mockRejectedValue({ message: "The last administrator cannot be deactivated." });
    const { store } = renderWithProviders(<UserManagement />, state);
    await userEvent.click(await screen.findByRole("button", { name: "Manage" }));
    await userEvent.click(await screen.findByRole("checkbox", { name: "instructor" }));
    await userEvent.click(screen.getByRole("button", { name: "Save roles" }));
    expect(adminService.setRoles).toHaveBeenCalledWith(1, ["student", "instructor"]);
    await waitFor(() => expect(screen.getByRole("button", { name: "Deactivate" })).toBeEnabled());
    await userEvent.click(screen.getByRole("button", { name: "Deactivate" }));
    await waitFor(() => expect(JSON.stringify(store.getState().ui)).toContain("last administrator"));
  });

  it("does not let admins deactivate themselves", async () => {
    const me = { ...adminUser, is_active: true, email_verified: true };
    adminService.listUsers.mockResolvedValue({ items: [me], pagination: { page: 1, pages: 1, total: 1 } });
    adminService.getUser.mockResolvedValue({ user: me, history: [] });
    renderWithProviders(<UserManagement />, state);
    await userEvent.click(await screen.findByRole("button", { name: "Manage" }));
    expect(await screen.findByRole("button", { name: "Deactivate" })).toBeDisabled();
  });
});
