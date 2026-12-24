/**
 * FILE: src/pages/shared/LabManagement.test.jsx
 * PURPOSE: Lab management: create payload, locks, admin review and stop.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

vi.mock("../../services/labService", async (importOriginal) => ({
  ...(await importOriginal()),
  manageLabs: { options: vi.fn(), list: vi.fn(), get: vi.fn(), create: vi.fn(), update: vi.fn(), review: vi.fn(), submit: vi.fn(), sessions: vi.fn(), active: vi.fn(), stopSession: vi.fn() },
}));

import { manageLabs } from "../../services/labService";
import { firstMessage } from "../../utils/formErrors";
import { LabManagement } from "./LabManagement";
import { adminUser, renderWithProviders } from "../../test/utils";

const state = { auth: { user: adminUser, status: "authenticated", error: null } };
const OPTIONS = {
  templates: [{ key: "linux-files", label: "Files", machines: ["workstation"], networked: false, tokens: ["hidden"] }],
  categories: [{ slug: "linux-fundamentals", label: "Linux fundamentals" }], courses: [],
  maximums: { duration_minutes: 120, cpu_millis: 1000, memory_mb: 256, min_memory_mb: 64 },
};
const LAB = {
  id: 5, title: "My lab", summary: "", description: "d", objectives: ["a"], prerequisites: "", instructions: "i", category: "linux-fundamentals",
  category_label: "Linux fundamentals", difficulty: "beginner", estimated_minutes: 30, template_key: "linux-files", duration_minutes: 60, cpu_millis: 500,
  memory_mb: 128, course_id: null, status: "pending_review", task_count: 1, author: { name: "Ivy" }, updated_at: "2026-12-20T10:00:00+00:00", approvals: [],
  usage: { sessions: 3, learners: 2, completed: 1, average_score: 50 },
  tasks: [{ id: 9, title: "One", instructions: "", hint: "", points: 10, token_key: null, has_answer: true }],
};

describe("LabManagement", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    manageLabs.options.mockResolvedValue(OPTIONS);
    manageLabs.sessions.mockResolvedValue([]);
    manageLabs.active.mockResolvedValue([]);
  });

  it("creates a lab from a template; task errors are readable", async () => {
    manageLabs.create.mockRejectedValueOnce({ message: "Validation failed.", details: { tasks: { 0: { title: ["Too short."] } } } });
    renderWithProviders(<LabManagement role="instructor" />, { preloadedState: state, route: "/?edit=new" });
    await userEvent.type(await screen.findByLabelText(/^Title/), "New lab");
    await userEvent.type(screen.getByLabelText(/^Task title/), "Find it");
    await userEvent.selectOptions(screen.getByLabelText("Checked by"), "hidden");
    await userEvent.click(screen.getByRole("button", { name: "Create lab" }));
    expect(await screen.findByText("Too short.")).toBeInTheDocument();
    const body = manageLabs.create.mock.calls[0][0];
    expect(body).toMatchObject({ title: "New lab", template_key: "linux-files", memory_mb: 128, course_id: null });
    expect(body.tasks).toEqual([{ id: null, title: "Find it", instructions: "", hint: "", points: 10, token_key: "hidden" }]);
  });

  it("locks submitted labs for instructors and keeps answers when an admin saves", async () => {
    manageLabs.get.mockResolvedValue(LAB);
    const { unmount } = renderWithProviders(<LabManagement role="instructor" />, { preloadedState: state, route: "/?edit=5" });
    expect(await screen.findByText(/only an administrator can edit/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Save changes" })).not.toBeInTheDocument();
    unmount();
    manageLabs.update.mockResolvedValue(LAB);
    renderWithProviders(<LabManagement role="admin" />, { preloadedState: state, route: "/?edit=5" });
    await userEvent.click(await screen.findByRole("button", { name: "Save changes" }));
    await waitFor(() => expect(manageLabs.update).toHaveBeenCalled());
    expect(manageLabs.update.mock.calls[0][1].tasks[0]).toEqual({ id: 9, title: "One", instructions: "", hint: "", points: 10 });
    manageLabs.review.mockResolvedValue({ ...LAB, status: "published" });
    await userEvent.click(screen.getByRole("button", { name: "Approve and publish" }));
    expect(manageLabs.review).toHaveBeenCalledWith(5, "approve", "");
  });

  it("lets admins stop a running lab", async () => {
    manageLabs.list.mockResolvedValue([LAB]);
    manageLabs.active.mockResolvedValue([{ id: "s1", user: "Sam", status: "running", started_at: "2026-12-20T10:00:00+00:00", lab: { title: "My lab" } }]);
    manageLabs.stopSession.mockResolvedValue({});
    renderWithProviders(<LabManagement role="admin" />, { preloadedState: state });
    expect(await screen.findByText("1 / 3")).toBeInTheDocument();
    await userEvent.click(await screen.findByRole("button", { name: "Stop the lab of Sam" }));
    expect(manageLabs.stopSession).toHaveBeenCalledWith("s1");
  });

  it("finds nested messages", () => {
    expect([firstMessage(["a"]), firstMessage({ 0: { t: ["b"] } }), firstMessage(undefined)]).toEqual(["a", "b", ""]);
  });
});
