/**
 * FILE: src/components/layout/NotificationBell.test.jsx
 * PURPOSE: Tests for the bell in the header: unread count, opening, marking as read.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route } from "react-router-dom";

vi.mock("../../services/accountService", async (importOriginal) => ({
  ...(await importOriginal()),
  notifications: { unreadCount: vi.fn(), list: vi.fn(), markRead: vi.fn(), markAllRead: vi.fn() },
}));

import { notifications } from "../../services/accountService";
import { NotificationBell } from "./NotificationBell";
import { renderWithProviders } from "../../test/utils";

const ITEMS = [
  { id: 1, title: "Enrolled in Linux", body: null, link: "/app/student/learn/linux", is_read: false, created_at: new Date().toISOString() },
  { id: 2, title: "Welcome to CyberArena", body: "Verified", link: null, is_read: true, created_at: new Date().toISOString() },
];

describe("NotificationBell", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    notifications.unreadCount.mockResolvedValue(1);
    notifications.list.mockResolvedValue({ items: ITEMS, unread_count: 1 });
    notifications.markRead.mockResolvedValue({});
    notifications.markAllRead.mockResolvedValue({ updated: 1 });
  });

  it("shows the unread count from the API", async () => {
    renderWithProviders(<NotificationBell />);
    expect(await screen.findByRole("button", { name: "Notifications, 1 unread" })).toBeInTheDocument();
  });

  it("opens the list and navigates to a notification, marking it read", async () => {
    renderWithProviders(<NotificationBell />, { extraRoutes: <Route path="/app/student/learn/linux" element={<div>course workspace</div>} /> });
    await userEvent.click(await screen.findByRole("button", { name: /notifications, 1 unread/i }));
    await userEvent.click(await screen.findByText("Enrolled in Linux"));
    expect(notifications.markRead).toHaveBeenCalledWith(1);
    expect(await screen.findByText("course workspace")).toBeInTheDocument();
  });

  it("marks all as read", async () => {
    renderWithProviders(<NotificationBell />);
    await userEvent.click(await screen.findByRole("button", { name: /notifications, 1 unread/i }));
    await userEvent.click(await screen.findByRole("button", { name: "Mark all read" }));
    expect(notifications.markAllRead).toHaveBeenCalled();
    await waitFor(() => expect(screen.getByRole("button", { name: "Notifications" })).toBeInTheDocument());
  });
});
