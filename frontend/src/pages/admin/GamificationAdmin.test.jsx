/** Staff pages for badges, certificates, announcements and retention (Phase 8). */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

const { mocked } = vi.hoisted(() => ({ mocked: (group) => Object.fromEntries(Object.keys(group).map((k) => [k, vi.fn()])) }));
vi.mock("../../services/gamificationService", async (importOriginal) => {
  const o = await importOriginal();
  return { ...o, manageAchievements: mocked(o.manageAchievements), manageCertificates: mocked(o.manageCertificates), manageAnnouncements: mocked(o.manageAnnouncements) };
});
vi.mock("../../services/manageService", async (importOriginal) => {
  const o = await importOriginal();
  return { ...o, analytics: mocked(o.analytics) };
});

import { Retention } from "../../components/analytics/Retention";
import { manageAchievements, manageAnnouncements, manageCertificates } from "../../services/gamificationService";
import { analytics } from "../../services/manageService";
import { adminUser, renderWithProviders } from "../../test/utils";
import { AnnouncementManagement, toLocalInput } from "../shared/AnnouncementManagement";
import { AchievementAdmin } from "./AchievementAdmin";

const state = { preloadedState: { auth: { user: adminUser, status: "authenticated", error: null } } };
const BADGES = {
  achievements: [{ id: 1, title: "First Steps", description: "One lesson", category: "learning", metric: "lessons_completed", metric_label: "Lessons completed", threshold: 1, points: 10, is_active: true, earned_by: 3 }],
  metrics: [{ key: "lessons_completed", label: "Lessons completed" }, { key: "labs_completed", label: "Labs completed" }],
  categories: [{ key: "learning", label: "Learning" }, { key: "labs", label: "Labs" }],
};
const NEWS = { announcements: [], courses: [{ id: 7, title: "Linux" }], audiences: [{ key: "everyone", label: "Everyone" }, { key: "course", label: "Learners of one course" }] };

beforeEach(() => vi.resetAllMocks());

describe("AchievementAdmin", () => {
  it("creates a badge with numbers and shows server errors", async () => {
    manageAchievements.list.mockResolvedValue(BADGES);
    manageAchievements.create.mockRejectedValueOnce(Object.assign(new Error("Validation failed."), { details: { title: ["Too short."] } })).mockResolvedValue({});
    renderWithProviders(<AchievementAdmin />, state);
    await userEvent.click(await screen.findByRole("button", { name: "New badge" }));
    await userEvent.type(screen.getByLabelText(/Title/), "Lab Fan");
    await userEvent.type(screen.getByLabelText(/Description/), "Three labs");
    await userEvent.selectOptions(screen.getByLabelText("What is counted"), "labs_completed");
    await userEvent.clear(screen.getByLabelText("Number to reach"));
    await userEvent.type(screen.getByLabelText("Number to reach"), "3");
    await userEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(await screen.findByText("Too short.")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Save" }));
    await waitFor(() => expect(manageAchievements.create).toHaveBeenLastCalledWith(
      { title: "Lab Fan", description: "Three labs", category: "learning", metric: "labs_completed", threshold: 3, points: 10, is_active: true }));
    expect(await screen.findByRole("button", { name: "First Steps" })).toBeInTheDocument(); // back on the list
  });

  it("locks the rule of a badge that was already earned", async () => {
    manageAchievements.list.mockResolvedValue(BADGES);
    renderWithProviders(<AchievementAdmin />, { ...state, route: "/?edit=1" });
    expect(await screen.findByText(/3 learners already earned/)).toBeInTheDocument();
    for (const label of ["What is counted", "Number to reach", "Bonus points"]) expect(screen.getByLabelText(label)).toBeDisabled();
    expect(screen.queryByRole("button", { name: /Delete/ })).not.toBeInTheDocument();
  });

  it("needs a reason to revoke a certificate", async () => {
    manageCertificates.list.mockResolvedValue({ items: [{ id: 4, code: "CA-1", learner_name: "Sam", course_title: "Linux", issued_at: "2026-12-20T10:00:00+00:00", valid: true }], pagination: { page: 1, pages: 1, total: 1 } });
    manageCertificates.revoke.mockResolvedValue({});
    renderWithProviders(<AchievementAdmin />, { ...state, route: "/?tab=certificates" });
    await userEvent.click(await screen.findByRole("button", { name: "Revoke CA-1" }));
    const submit = screen.getByRole("button", { name: "Revoke certificate" });
    expect(submit).toBeDisabled();
    await userEvent.type(screen.getByLabelText(/Why revoke/), "Shared account");
    await userEvent.click(submit);
    expect(manageCertificates.revoke).toHaveBeenCalledWith(4, "Shared account");
  });
});

describe("AnnouncementManagement", () => {
  it("saves, asks once more, then publishes to one course", async () => {
    manageAnnouncements.list.mockResolvedValue(NEWS);
    manageAnnouncements.create.mockResolvedValue({ id: 9, status: "draft", course_id: 7 });
    manageAnnouncements.publish.mockResolvedValue({ notified: 2 });
    renderWithProviders(<AnnouncementManagement role="admin" />, state);
    await userEvent.click(await screen.findByRole("button", { name: "New announcement" }));
    await userEvent.type(screen.getByLabelText(/Title/), "Exam");
    await userEvent.type(screen.getByLabelText(/Text/), "On Friday");
    await userEvent.selectOptions(screen.getByLabelText("Audience"), "course");
    await userEvent.click(screen.getByRole("button", { name: "Publish" }));
    expect(manageAnnouncements.publish).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole("button", { name: /Really publish/ }));
    await waitFor(() => expect(manageAnnouncements.publish).toHaveBeenCalledWith(9));
    expect(manageAnnouncements.create).toHaveBeenCalledWith({ title: "Exam", body: "On Friday", expires_at: null, audience: "course", course_id: 7 });
    expect(await screen.findByRole("button", { name: "New announcement" })).toBeInTheDocument();
  });

  it("keeps the audience of a published announcement", async () => {
    const item = { id: 3, title: "Old", body: "Text", audience: "everyone", audience_label: "Everyone", course_id: null, status: "published", expires_at: null, published_at: "2026-12-20T10:00:00+00:00" };
    manageAnnouncements.list.mockResolvedValue({ ...NEWS, announcements: [item] });
    manageAnnouncements.update.mockResolvedValue(item);
    renderWithProviders(<AnnouncementManagement role="admin" />, { ...state, route: "/?edit=3" });
    expect(await screen.findByLabelText("Audience")).toBeDisabled();
    expect(screen.queryByRole("button", { name: "Publish" })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Save changes" }));
    expect(manageAnnouncements.update).toHaveBeenCalledWith(3, { title: "Old", body: "Text", expires_at: null });
  });

  it("keeps the end time when it is shown and saved again", () => {
    const iso = "2026-12-31T18:30:00.000Z";
    expect(new Date(toLocalInput(iso)).toISOString()).toBe(iso);
    expect(toLocalInput(null)).toBe("");
  });
});

it("retention shows unfinished weeks as a dash", async () => {
  analytics.retention.mockResolvedValue({ weeks: 2, cohorts: [{ week_start: "2026-12-14", students: 4, weeks: [{ active: 2, percent: 50 }, null] }, { week_start: "2026-12-21", students: 0, weeks: [null] }] });
  renderWithProviders(<Retention />, state);
  expect(await screen.findByText("50%")).toHaveAttribute("title", "2 of 4 students");
  expect(screen.getAllByText("—")).toHaveLength(3);
});
