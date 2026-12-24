/**
 * FILE: src/pages/student/Ctf.test.jsx
 * PURPOSE: Tests for challenges and leaderboard: hints, wrong and right flags.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

vi.mock("../../services/ctfService", async (importOriginal) => ({
  ...(await importOriginal()),
  ctf: { challenges: vi.fn(), challenge: vi.fn(), unlockHint: vi.fn(), submit: vi.fn(), submissions: vi.fn(), leaderboard: vi.fn() },
}));

import { ctf } from "../../services/ctfService";
import { CtfChallenges } from "./CtfChallenges";
import { ChallengeDetail } from "./ChallengeDetail";
import { Leaderboard } from "./Leaderboard";
import { renderWithProviders, studentUser } from "../../test/utils";

const state = { auth: { user: studentUser, status: "authenticated", error: null } };
const CARD = { id: 1, slug: "magic-bytes", title: "Magic bytes", summary: "Identify a file", category: "digital-forensics",
  category_label: "Digital forensics", difficulty: "intermediate", points: 150, hint_count: 2, solves: 4, solved: false, attempts: 1 };
const DETAIL = { ...CARD, description: "First bytes: `89 50 4E 47`", author: "Ivy", hint_penalty: 0, can_score: true,
  points_awarded: null, submissions: [],
  hints: [{ id: 11, position: 1, cost: 30, unlocked: false, content: null }] };

describe("CTF pages", () => {
  beforeEach(() => vi.clearAllMocks());

  it("lists challenges with the learner's summary", async () => {
    ctf.challenges.mockResolvedValue({
      challenges: [CARD, { ...CARD, id: 2, slug: "b64", title: "Base64", solved: true, category_label: "Cryptography" }],
      categories: [{ slug: "digital-forensics", label: "Digital forensics", total: 1, solved: 0 }],
      summary: { points: 50, solved: 1, total_challenges: 2, rank: 3, can_score: true },
    });
    renderWithProviders(<CtfChallenges />, { preloadedState: state });
    expect(await screen.findByRole("link", { name: "Magic bytes" })).toHaveAttribute("href", "/app/student/ctf/magic-bytes");
    expect(screen.getByText("1 / 2")).toBeInTheDocument();
    expect(screen.getByText("#3")).toBeInTheDocument();
    expect(screen.getByText("Solved", { selector: ".ca-badge" })).toBeInTheDocument();
    await userEvent.selectOptions(screen.getByLabelText("Status"), "unsolved");
    expect(ctf.challenges).toHaveBeenLastCalledWith({ status: "unsolved" });
  });

  it("submits a flag and shows the server's verdict; never contains the flag", async () => {
    ctf.challenge.mockResolvedValue(DETAIL);
    ctf.submit.mockResolvedValueOnce({ correct: false, message: "Incorrect flag. Check the format and try again." })
      .mockResolvedValueOnce({ correct: true, message: "Correct! +150 points." });
    renderWithProviders(<ChallengeDetail />, { preloadedState: state, route: "/ctf/magic-bytes", path: "/ctf/:slug" });
    const input = await screen.findByLabelText("Flag");
    expect(screen.getByText("Solving now earns 150 points.")).toBeInTheDocument();

    await userEvent.type(input, "CA{{jpg}");
    await userEvent.click(screen.getByRole("button", { name: /submit flag/i }));
    expect(ctf.submit).toHaveBeenCalledWith("magic-bytes", "CA{jpg}");
    expect(await screen.findByText(/Incorrect flag/)).toBeInTheDocument();

    await userEvent.clear(input);
    await userEvent.type(input, "CA{{png}");
    await userEvent.click(screen.getByRole("button", { name: /submit flag/i }));
    expect(await screen.findByText("Correct! +150 points.")).toBeInTheDocument();
  });

  it("asks before unlocking a hint that costs points", async () => {
    ctf.challenge.mockResolvedValue(DETAIL);
    ctf.unlockHint.mockResolvedValue({ id: 11, content: "PNG", cost: 30, unlocked: true });
    renderWithProviders(<ChallengeDetail />, { preloadedState: state, route: "/ctf/magic-bytes", path: "/ctf/:slug" });
    await userEvent.click(await screen.findByRole("button", { name: /show hint 1/i }));
    expect(ctf.unlockHint).not.toHaveBeenCalled();
    expect(screen.getByText(/lowers this challenge's award by 30 points/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Unlock" }));
    expect(ctf.unlockHint).toHaveBeenCalledWith("magic-bytes", 11);
  });

  it("shows a friendly message when rate limited", async () => {
    ctf.challenge.mockResolvedValue(DETAIL);
    ctf.submit.mockRejectedValue({ status: 429, message: "Too Many Requests" });
    renderWithProviders(<ChallengeDetail />, { preloadedState: state, route: "/ctf/magic-bytes", path: "/ctf/:slug" });
    await userEvent.type(await screen.findByLabelText("Flag"), "x");
    await userEvent.click(screen.getByRole("button", { name: /submit flag/i }));
    expect(await screen.findByText(/Too many attempts/)).toBeInTheDocument();
  });

  it("renders the leaderboard and switches period", async () => {
    ctf.leaderboard.mockResolvedValue({
      period: "all", total_ranked: 2,
      me: { rank: 2, points: 50, solved: 1, hidden: false, is_me: true, name: "Sam Student", user_id: 1 },
      entries: [
        { rank: 1, user_id: 5, name: "Bob", avatar_url: null, points: 100, solved: 1, is_me: false, hidden: false },
        { rank: 2, user_id: 1, name: "Sam Student", avatar_url: null, points: 50, solved: 1, is_me: true, hidden: false },
      ],
    });
    renderWithProviders(<Leaderboard />, { preloadedState: state });
    expect(await screen.findByText("Bob")).toBeInTheDocument();
    expect(screen.getByText("You")).toBeInTheDocument();
    expect(screen.getByText("of 2 ranked learners")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("tab", { name: "This week" }));
    expect(ctf.leaderboard).toHaveBeenLastCalledWith("weekly");
  });
});
