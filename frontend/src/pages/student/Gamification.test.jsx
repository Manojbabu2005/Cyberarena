/** Achievements, certificates, announcements, public profile, analytics (Phase 8). */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { act, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route } from "react-router-dom";

vi.mock("../../services/gamificationService", async (importOriginal) => {
  const original = await importOriginal();
  return { ...original, gamification: Object.fromEntries(Object.keys(original.gamification).map((k) => [k, vi.fn()])) };
});

import { AppLayout } from "../../components/layout/AppLayout";
import { ToastContainer } from "../../components/ui";
import { announceResult } from "../../services/events";
import { gamification } from "../../services/gamificationService";
import { renderWithProviders, studentUser } from "../../test/utils";
import { CertificatePage } from "../public/CertificatePage";
import { Achievements } from "./Achievements";
import { Announcements } from "./Announcements";
import { LearnerProfile } from "./LearnerProfile";
import { MyAnalytics } from "./MyAnalytics";

const state = { auth: { user: studentUser, status: "authenticated", error: null } };
const level = { level: 2, name: "Explorer", points: 160, level_start: 100, next_level_at: 300, progress_percent: 30 };
const base = { category: "learning", category_label: "Learning", metric: "lessons_completed", points: 10 };
const CERT = { code: "CA-ABCD-EFGH-JKLM-NPQR", learner_name: "Sam Student", course_title: "Linux", instructor_name: "Ivy", completed_at: "2026-12-20T10:00:00+00:00",
  issued_at: "2026-12-20T10:00:00+00:00", valid: true, revoked_at: null, revoked_reason: null };
const notFound = Object.assign(new Error("No"), { status: 404 });

beforeEach(() => vi.resetAllMocks());

describe("Achievements", () => {
  it("shows level, earned badges, progress of the others and certificates", async () => {
    gamification.achievements.mockResolvedValue({ eligible: true, earned_count: 1, total: 2, level, items: [
      { ...base, id: 1, title: "First Steps", description: "One lesson", threshold: 1, earned_at: "2026-12-20T10:00:00+00:00" },
      { ...base, id: 2, title: "Steady Learner", description: "Ten lessons", threshold: 10, earned_at: null, value: 4, progress_percent: 40 }] });
    gamification.certificates.mockResolvedValue([CERT]);
    renderWithProviders(<Achievements />, { preloadedState: state });
    expect(await screen.findByText("Level 2 · Explorer")).toBeInTheDocument();
    expect(screen.getByText("160 points · 140 to level 3")).toBeInTheDocument();
    expect(screen.getByText(/^Earned /)).toBeInTheDocument();
    expect(screen.getByText(/^4 of 10/)).toBeInTheDocument();
    expect(screen.getByRole("progressbar", { name: "Steady Learner progress" })).toHaveAttribute("aria-valuenow", "40");
    expect(await screen.findByRole("link", { name: "Linux" })).toHaveAttribute("href", `/certificates/${CERT.code}`);
  });

  it("tells staff that they do not earn badges", async () => {
    gamification.achievements.mockResolvedValue({ eligible: false, earned_count: 0, total: 0, level, items: [] });
    gamification.certificates.mockResolvedValue([]);
    renderWithProviders(<Achievements />, { preloadedState: state });
    expect(await screen.findByText(/do not earn badges/)).toBeInTheDocument();
    expect(await screen.findByText("No certificates yet.")).toBeInTheDocument();
  });
});

describe("CertificatePage", () => {
  const open = (route) => renderWithProviders(<CertificatePage />, { route, path: "/certificates", extraRoutes: <Route path="/certificates/:code" element={<CertificatePage />} /> });

  it("checks a typed code and offers printing", async () => {
    gamification.verify.mockResolvedValue(CERT);
    window.print = vi.fn();
    open("/certificates");
    await userEvent.type(screen.getByLabelText("Certificate code"), ` ${CERT.code} `);
    await userEvent.click(screen.getByRole("button", { name: "Check" }));
    expect(await screen.findByText("Valid certificate")).toBeInTheDocument();
    expect(gamification.verify).toHaveBeenCalledWith(CERT.code);
    expect(screen.getByRole("heading", { name: "Sam Student" })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /save as PDF/ }));
    expect(window.print).toHaveBeenCalled();
  });

  it("never shows a revoked or unknown certificate as valid", async () => {
    gamification.verify.mockResolvedValue({ ...CERT, valid: false, revoked_at: "2026-12-22T10:00:00+00:00" });
    const { unmount } = open(`/certificates/${CERT.code}`);
    expect(await screen.findByText("This certificate was revoked")).toBeInTheDocument();
    expect(screen.queryByText("Certificate of completion")).not.toBeInTheDocument();
    unmount();
    gamification.verify.mockRejectedValue(notFound);
    open("/certificates/CA-X");
    expect(await screen.findByText("Not found")).toBeInTheDocument();
    expect(screen.queryByText("Certificate of completion")).not.toBeInTheDocument();
  });
});

describe("community pages", () => {
  it("lists announcements and does not run HTML in them", async () => {
    gamification.announcements.mockResolvedValue([
      { id: 1, title: "Exam", body: "**Friday** <img src=x onerror=alert(1)>", author: "Ivy", published_at: "2026-12-20T10:00:00+00:00", course: { slug: "linux", title: "Linux" } }]);
    const { container } = renderWithProviders(<Announcements />, { preloadedState: state });
    expect(await screen.findByRole("heading", { name: "Exam" })).toBeInTheDocument();
    expect(screen.getByText("Friday").tagName).toBe("STRONG");
    expect(container.querySelector("img")).toBeNull();
  });

  it("hides the level when the learner is not on the leaderboard, and private profiles completely", async () => {
    const profile = { id: 5, name: "Olga", avatar_url: null, bio: "", skills: [], member_since: "2026-12-01T00:00:00+00:00", is_me: false, is_public: true, level: null, achievements: [], completed_courses: [] };
    gamification.learner.mockResolvedValue(profile);
    const opts = { preloadedState: state, route: "/learners/5", path: "/learners/:id" };
    const { unmount } = renderWithProviders(<LearnerProfile />, opts);
    expect(await screen.findByRole("heading", { name: "Olga" })).toBeInTheDocument();
    expect(screen.queryByText(/^Level/)).not.toBeInTheDocument();
    unmount();
    gamification.learner.mockRejectedValue(notFound);
    renderWithProviders(<LearnerProfile />, opts);
    expect(await screen.findByText("Profile not available")).toBeInTheDocument();
  });

  it("shows a dash instead of 0 % when there is nothing to calculate", async () => {
    gamification.analytics.mockResolvedValue({ level, points: [{ date: "2026-12-24", count: 0 }], activity: [{ date: "2026-12-24", count: 3 }], courses: [], quizzes: [],
      labs: { completed: 0, available: 2, sessions: 0, average_best_score: null },
      challenges: [{ category: "linux", label: "Linux", solved: 0, available: 3, attempts: 0, accuracy: null }] });
    renderWithProviders(<MyAnalytics />, { preloadedState: state });
    const row = (await screen.findByText("0 of 3")).closest("tr");
    expect(within(row).getByText("—")).toBeInTheDocument();
    expect(screen.getByText("No points in this period.")).toBeInTheDocument();
    await userEvent.selectOptions(screen.getByLabelText("Period"), "7");
    expect(gamification.analytics).toHaveBeenLastCalledWith(7);
  });
});

it("shows a toast for a badge the server reports", async () => {
  renderWithProviders(<><AppLayout /><ToastContainer /></>, { preloadedState: state });
  const result = { correct: true, new_achievements: [{ title: "First Flag", description: "Solve one.", points: 10 }] };
  act(() => { expect(announceResult(result)).toBe(result); announceResult({ new_achievements: [] }); announceResult(undefined); });
  expect(await screen.findByText("Badge earned: First Flag")).toBeInTheDocument();
  expect(screen.getByText("Solve one. +10 points")).toBeInTheDocument();
});
