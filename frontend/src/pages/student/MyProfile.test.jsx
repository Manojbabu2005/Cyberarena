/**
 * FILE: src/pages/student/MyProfile.test.jsx
 * PURPOSE: Tests for editing the profile and its picture.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { screen, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

vi.mock("../../services/accountService", async (importOriginal) => ({
  ...(await importOriginal()),
  account: { profile: vi.fn(), updateProfile: vi.fn(), uploadAvatar: vi.fn(), removeAvatar: vi.fn() },
}));

import { account } from "../../services/accountService";
import { MyProfile } from "./MyProfile";
import { renderWithProviders, studentUser } from "../../test/utils";

const PROFILE = {
  user: { ...studentUser }, bio: "", skills: [], avatar_url: null, is_public: false, show_on_leaderboard: true,
  member_since: "2026-12-01T00:00:00+00:00", completed_courses: [], achievements: [{ id: 1, title: "First Steps" }],
  level: { level: 1, name: "Newcomer", points: 0, level_start: 0, next_level_at: 100, progress_percent: 0 },
  stats: { enrolled_courses: 1, completed_courses: 0, completed_lessons: 2, learning_minutes: 16,
    quiz: { attempts: 1, quizzes_passed: 1, average_best_score: 100 } },
};
const state = { auth: { user: studentUser, status: "authenticated", error: null } };

describe("MyProfile", () => {
  beforeEach(() => vi.clearAllMocks());

  it("shows profile data and statistics", async () => {
    account.profile.mockResolvedValue(PROFILE);
    renderWithProviders(<MyProfile />, { preloadedState: state });
    expect(await screen.findByRole("heading", { name: "Sam Student" })).toBeInTheDocument();
    expect(screen.getByText("s@example.com")).toBeInTheDocument();
    expect(screen.getByText("Private profile")).toBeInTheDocument();
    expect(screen.getByText("100%")).toBeInTheDocument();
    expect(screen.getByText("First Steps")).toBeInTheDocument();
  });

  it("edits name, bio and skills and updates the header user", async () => {
    account.profile.mockResolvedValue(PROFILE);
    account.updateProfile.mockImplementation(async (changes) => ({
      ...PROFILE, bio: changes.bio, skills: changes.skills, user: { ...PROFILE.user, full_name: changes.full_name },
    }));
    const { store } = renderWithProviders(<MyProfile />, { preloadedState: state });
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: "Edit profile" }));
    const name = screen.getByLabelText(/Full name/);
    await user.clear(name);
    await user.type(name, "Samira Student");
    await user.type(screen.getByLabelText("Biography"), "Blue team");
    await user.type(screen.getByLabelText("Skills"), "Linux{Enter}");
    await user.type(screen.getByLabelText("Skills"), "linux{Enter}"); // duplicate ignored
    await user.click(screen.getByRole("button", { name: "Save profile" }));
    expect(account.updateProfile).toHaveBeenCalledWith({ full_name: "Samira Student", bio: "Blue team", skills: ["Linux"] });
    expect(await screen.findByText("Profile saved.")).toBeInTheDocument();
    expect(store.getState().auth.user.full_name).toBe("Samira Student");
  });

  it("rejects unsupported or large images before uploading", async () => {
    account.profile.mockResolvedValue(PROFILE);
    renderWithProviders(<MyProfile />, { preloadedState: state });
    const input = await screen.findByLabelText("Upload profile picture");
    fireEvent.change(input, { target: { files: [new File(["<svg/>"], "x.svg", { type: "image/svg+xml" })] } });
    expect(await screen.findByRole("alert")).toHaveTextContent("PNG, JPEG or WebP");
    const big = new File([new Uint8Array(600 * 1024)], "big.png", { type: "image/png" });
    fireEvent.change(input, { target: { files: [big] } });
    expect(await screen.findByRole("alert")).toHaveTextContent("512 kB");
    expect(account.uploadAvatar).not.toHaveBeenCalled();
  });

  it("uploads a valid image and shows it", async () => {
    account.profile.mockResolvedValue(PROFILE);
    account.uploadAvatar.mockResolvedValue({ ...PROFILE, avatar_url: "/api/v1/media/avatars/abc.png" });
    const { store } = renderWithProviders(<MyProfile />, { preloadedState: state });
    const input = await screen.findByLabelText("Upload profile picture");
    fireEvent.change(input, { target: { files: [new File([new Uint8Array(10)], "me.png", { type: "image/png" })] } });
    expect(await screen.findByText("Profile picture updated.")).toBeInTheDocument();
    expect(store.getState().auth.user.avatar_url).toBe("/api/v1/media/avatars/abc.png");
  });
});
