/**
 * FILE: src/pages/public/PublicPages.test.jsx
 * PURPOSE: The public pages must be honest: real numbers or none, a contact
 * form that reports what the server said, no paid plans; plus the admin inbox.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

vi.mock("../../services/learningService", async (importOriginal) => ({
  ...(await importOriginal()),
  catalog: { stats: vi.fn(), categories: vi.fn(), paths: vi.fn(), courses: vi.fn() },
}));
vi.mock("../../services/contactService", async (importOriginal) => ({ ...(await importOriginal()), sendContactMessage: vi.fn() }));
vi.mock("../../services/adminService", () => ({ adminService: { listMessages: vi.fn(), setMessageStatus: vi.fn(), deleteMessage: vi.fn() } }));

import { adminService } from "../../services/adminService";
import { sendContactMessage } from "../../services/contactService";
import { catalog } from "../../services/learningService";
import { renderWithProviders } from "../../test/utils";
import { ContactMessages } from "../admin/ContactMessages";
import { Contact } from "./Contact";
import { Courses } from "./Courses";
import { Home } from "./Home";
import { Pricing } from "./Pricing";

beforeEach(() => {
  vi.resetAllMocks();
  catalog.paths.mockResolvedValue([]);
  catalog.courses.mockResolvedValue({ items: [] });
  catalog.categories.mockResolvedValue([{ slug: "linux", name: "Linux" }]);
});

describe("Home", () => {
  it("shows the counts of the API and links categories to the filtered catalogue", async () => {
    catalog.stats.mockResolvedValue({ courses: 3, learning_paths: 1, labs: 0, challenges: 7 });
    renderWithProviders(<Home />);
    const stats = await screen.findByRole("region", { name: "Published content" });
    expect(stats).toHaveTextContent("3Courses1Learning paths0Virtual labs7CTF challenges");
    expect(await screen.findByRole("link", { name: "Linux" })).toHaveAttribute("href", "/courses?category=linux");
    expect(screen.getByText(/invented examples, not reviews/)).toBeInTheDocument();
  });

  it("shows no numbers when they cannot be loaded", async () => {
    catalog.stats.mockRejectedValue(new Error("offline"));
    renderWithProviders(<Home />);
    await screen.findByRole("link", { name: "Linux" });
    expect(screen.queryByRole("region", { name: "Published content" })).not.toBeInTheDocument();
  });
});

it("opens the catalogue with the category from the address", async () => {
  renderWithProviders(<Courses />, { route: "/courses?category=linux" });
  await waitFor(() => expect(catalog.courses).toHaveBeenCalledWith(expect.objectContaining({ category: "linux" })));
});

it("offers no paid plan", () => {
  const { container } = renderWithProviders(<Pricing />);
  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("free");
  expect(container.textContent).not.toMatch(/[$€₹]\s?\d|trial/i);
});

describe("Contact", () => {
  const fill = async () => {
    await userEvent.type(screen.getByLabelText(/Full name/), "Asha");
    await userEvent.type(screen.getByLabelText(/Email/), "asha@example.com");
    await userEvent.type(screen.getByLabelText(/Message/), "The lab page is broken.");
    await userEvent.click(screen.getByRole("button", { name: "Send message" }));
  };

  it("checks the fields before sending", async () => {
    renderWithProviders(<Contact />);
    await userEvent.click(screen.getByRole("button", { name: "Send message" }));
    expect(screen.getAllByRole("alert")).toHaveLength(3);
    expect(sendContactMessage).not.toHaveBeenCalled();
  });

  it("confirms only after the server accepted the message", async () => {
    sendContactMessage.mockResolvedValue({});
    renderWithProviders(<Contact />);
    await fill();
    expect(await screen.findByText("Message sent")).toBeInTheDocument();
    expect(sendContactMessage).toHaveBeenCalledWith({ name: "Asha", email: "asha@example.com", subject: "general", message: "The lab page is broken." });
    expect(screen.getByLabelText(/Message/)).toHaveValue("");
  });

  it("keeps the text when sending fails", async () => {
    sendContactMessage.mockRejectedValue(new Error("Too many requests."));
    renderWithProviders(<Contact />);
    await fill();
    expect(await screen.findByText("Too many requests.")).toBeInTheDocument();
    expect(screen.queryByText("Message sent")).not.toBeInTheDocument();
    expect(screen.getByLabelText(/Message/)).toHaveValue("The lab page is broken.");
  });
});

it("admin inbox shows text as text, marks and deletes", async () => {
  const message = { id: 5, name: "Asha", email: "a@example.com", subject_label: "Bug report", message: "<img src=x> broken", status: "new", created_at: "2026-12-24T10:00:00Z" };
  adminService.listMessages.mockResolvedValue({ items: [message], new_count: 1, pagination: { page: 1, pages: 1 } });
  const { container } = renderWithProviders(<ContactMessages />);
  expect(await screen.findByText("<img src=x> broken")).toBeInTheDocument();
  expect(container.querySelector("img")).toBeNull();
  await userEvent.click(screen.getByRole("button", { name: "Mark as handled" }));
  expect(adminService.setMessageStatus).toHaveBeenCalledWith(5, "handled");
  await userEvent.click(await screen.findByRole("button", { name: "Delete message from Asha" }));
  expect(adminService.deleteMessage).not.toHaveBeenCalled();
  await userEvent.click(screen.getByRole("button", { name: /Really delete/ }));
  expect(adminService.deleteMessage).toHaveBeenCalledWith(5);
});
