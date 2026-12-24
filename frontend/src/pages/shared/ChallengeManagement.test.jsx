/**
 * FILE: src/pages/shared/ChallengeManagement.test.jsx
 * PURPOSE: Tests for the challenge editor used by instructors and admins.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

vi.mock("../../services/ctfService", async (importOriginal) => ({
  ...(await importOriginal()),
  manageCtf: { list: vi.fn(), get: vi.fn(), create: vi.fn(), update: vi.fn(), submit: vi.fn(), review: vi.fn(), submissions: vi.fn() },
}));

import { manageCtf } from "../../services/ctfService";
import { ChallengeManagement } from "./ChallengeManagement";
import { adminUser, renderWithProviders } from "../../test/utils";

const instructor = { id: 7, email: "i@example.com", full_name: "Ivy", roles: ["instructor"], primary_role: "instructor" };
const DETAIL = {
  id: 4, slug: "port", title: "Port detective", summary: "", description: "Which port?", category: "networking",
  category_label: "Networking", difficulty: "beginner", points: 100, status: "draft", has_flag: true, flag_case_sensitive: true,
  hint_count: 0, hints: [], approvals: [], author: { id: 7, name: "Ivy" }, updated_at: "2026-12-22T10:00:00+00:00",
  stats: { attempts: 0, participants: 0, solves: 0, success_rate: 0 },
};

describe("ChallengeManagement", () => {
  beforeEach(() => vi.clearAllMocks());

  it("creates a challenge and sends the flag only when typed", async () => {
    manageCtf.create.mockResolvedValue(DETAIL);
    manageCtf.get.mockResolvedValue(DETAIL);
    manageCtf.submissions.mockResolvedValue([]);
    renderWithProviders(<ChallengeManagement role="instructor" />, {
      preloadedState: { auth: { user: instructor, status: "authenticated", error: null } }, route: "/?edit=new",
    });
    await userEvent.type(await screen.findByLabelText(/Title/), "Port detective");
    await userEvent.type(screen.getByLabelText("Flag"), "CA{{22}");
    await userEvent.selectOptions(screen.getByLabelText("Category"), "networking");
    await userEvent.click(screen.getByRole("button", { name: "Create challenge" }));
    expect(manageCtf.create).toHaveBeenCalledWith(expect.objectContaining({ title: "Port detective", flag: "CA{22}", category: "networking" }));

    // After saving, the editor shows the challenge; the flag field is empty and labelled as a replacement.
    expect(await screen.findByLabelText("Replace flag")).toHaveValue("");
    expect(screen.queryByText("CA{22}")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Submit for review" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /approve/i })).not.toBeInTheDocument();
  });

  it("lets admins approve, and editing without a flag keeps it", async () => {
    manageCtf.get.mockResolvedValue({ ...DETAIL, status: "pending_review" });
    manageCtf.update.mockResolvedValue(DETAIL);
    manageCtf.review.mockResolvedValue({ ...DETAIL, status: "published" });
    manageCtf.submissions.mockResolvedValue([]);
    renderWithProviders(<ChallengeManagement role="admin" />, {
      preloadedState: { auth: { user: adminUser, status: "authenticated", error: null } }, route: "/?edit=4",
    });
    await userEvent.click(await screen.findByRole("button", { name: "Save changes" }));
    expect(manageCtf.update.mock.calls[0][1]).not.toHaveProperty("flag");
    await userEvent.click(screen.getByRole("button", { name: "Approve and publish" }));
    expect(manageCtf.review).toHaveBeenCalledWith(4, "approve", "");
    expect(await screen.findByRole("button", { name: "Unpublish" })).toBeInTheDocument();
  });

  it("locks the form for instructors once submitted", async () => {
    manageCtf.get.mockResolvedValue({ ...DETAIL, status: "pending_review" });
    manageCtf.submissions.mockResolvedValue([]);
    renderWithProviders(<ChallengeManagement role="instructor" />, {
      preloadedState: { auth: { user: instructor, status: "authenticated", error: null } }, route: "/?edit=4",
    });
    expect(await screen.findByText(/only an administrator can edit it/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Save changes" })).not.toBeInTheDocument();
    expect(screen.getByLabelText(/Title/)).toBeDisabled();
  });
});
