/**
 * FILE: src/pages/student/Dashboard.test.jsx
 * PURPOSE: Tests for the student dashboard with data, without data and with an error.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { screen, within } from "@testing-library/react";

vi.mock("../../services/accountService", async (importOriginal) => ({
  ...(await importOriginal()),
  account: { dashboard: vi.fn() },
}));

import { account } from "../../services/accountService";
import { StudentDashboard } from "./Dashboard";
import { renderWithProviders, studentUser } from "../../test/utils";

const days = (fill = () => ({ lessons: 0, quizzes: 0 })) =>
  Array.from({ length: 14 }, (_, i) => ({ date: `2026-12-${String(9 + i).padStart(2, "0")}`, ...fill(i) }));

const EMPTY = {
  stats: { enrolled_courses: 0, active_courses: 0, completed_courses: 0, completed_lessons: 0, pending_lessons: 0,
    overall_progress_percent: 0, learning_minutes: 0, quiz: { attempts: 0, quizzes_attempted: 0, quizzes_passed: 0, average_best_score: null } },
  streak: { current_days: 0, longest_days: 0, active_today: false },
  activity: days(),
  recent_activity: [],
  courses: [],
  resume: null,
  recommendations: [{ id: 3, slug: "linux", title: "Linux Fundamentals", summary: "Shell basics", difficulty: "beginner",
    estimated_minutes: 36, lesson_count: 4, reason: "A good place to start" }],
  notifications: { recent: [], unread_count: 0 },
  ctf: { points: 0, solved: 0, total_challenges: 6, rank: null, can_score: true, recent: [] },
  achievements: { level: { level: 1, name: "Newcomer", points: 0, level_start: 0, next_level_at: 100, progress_percent: 0 }, earned_count: 0, total: 16, recent: [] },
  announcements: [{ id: 1, title: "Maintenance tonight", published_at: "2026-12-22T10:00:00+00:00", course: null }],
};

const state = { auth: { user: studentUser, status: "authenticated", error: null } };

describe("StudentDashboard", () => {
  beforeEach(() => vi.clearAllMocks());

  it("shows an honest empty state for a new learner", async () => {
    account.dashboard.mockResolvedValue(EMPTY);
    renderWithProviders(<StudentDashboard />, { preloadedState: state });
    expect(await screen.findByText("Welcome back, Sam")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /browse courses/i })).toBeInTheDocument();
    expect(screen.getByText("No quizzes taken yet")).toBeInTheDocument();
    expect(screen.getAllByText("No courses yet")).toHaveLength(2); // stat caption + empty card
    expect(screen.getByText("A good place to start")).toBeInTheDocument();
    expect(screen.getByText("Level 1 · Newcomer")).toBeInTheDocument();
    expect(screen.getByText("0 of 16 badges earned")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Maintenance tonight" })).toBeInTheDocument();
    expect(screen.queryByText(/preview data/i)).not.toBeInTheDocument();
    expect(screen.getByText("0 of 6 solved · 0 points")).toBeInTheDocument();
    expect(screen.getByText(/not solved a challenge yet/)).toBeInTheDocument();
  });

  it("renders real statistics, progress, activity and notifications", async () => {
    account.dashboard.mockResolvedValue({
      ...EMPTY,
      stats: { ...EMPTY.stats, enrolled_courses: 2, active_courses: 2, completed_lessons: 5, pending_lessons: 3,
        overall_progress_percent: 63, learning_minutes: 50,
        quiz: { attempts: 3, quizzes_attempted: 2, quizzes_passed: 1, average_best_score: 80 } },
      streak: { current_days: 3, longest_days: 4, active_today: true },
      activity: days((i) => ({ lessons: i === 13 ? 2 : 0, quizzes: i === 13 ? 1 : 0 })),
      recent_activity: [{ type: "lesson_completed", title: "Completed “What is a shell?”", course: "Linux Fundamentals",
        link: "/app/student/learn/linux/lessons/1", at: new Date().toISOString() }],
      courses: [{ id: 3, slug: "linux", title: "Linux Fundamentals",
        enrollment: { progress_percent: 50, completed: false, completed_lessons: 2, total_lessons: 4 } }],
      resume: { course_slug: "linux", course_title: "Linux Fundamentals", lesson_id: 2 },
      ctf: { points: 150, solved: 2, total_challenges: 6, rank: 3, can_score: true,
        recent: [{ slug: "magic-bytes", title: "Magic bytes", points_awarded: 150, at: new Date().toISOString() }] },
      notifications: { recent: [{ id: 9, title: "Quiz passed: Check (100%)", body: null, is_read: false, created_at: new Date().toISOString() }], unread_count: 1 },
    });
    renderWithProviders(<StudentDashboard />, { preloadedState: state });
    expect(await screen.findByText("63%")).toBeInTheDocument();
    expect(screen.getByText("80%")).toBeInTheDocument();
    expect(screen.getByText("1 of 2 quizzes passed")).toBeInTheDocument();
    expect(screen.getByText("3 days")).toBeInTheDocument();
    expect(screen.getByText("Continue with Linux Fundamentals.")).toBeInTheDocument();
    expect(screen.getByRole("progressbar", { name: "Linux Fundamentals progress" })).toHaveAttribute("aria-valuenow", "50");
    expect(screen.getByRole("link", { name: "Completed “What is a shell?”" })).toHaveAttribute("href", "/app/student/learn/linux/lessons/1");
    expect(screen.getByText("Quiz passed: Check (100%)")).toBeInTheDocument();
    const table = screen.getByRole("table", { name: "Daily learning activity" });
    expect(within(table).getAllByRole("row")).toHaveLength(15);
    expect(screen.getByText("2 of 6 solved · 150 points · rank #3")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Magic bytes" })).toHaveAttribute("href", "/app/student/ctf/magic-bytes");
  });

  it("shows an error with retry when the API fails", async () => {
    account.dashboard.mockRejectedValue({ message: "Network down" });
    renderWithProviders(<StudentDashboard />, { preloadedState: state });
    expect(await screen.findByText(/Network down/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Retry" })).toBeInTheDocument();
  });
});
