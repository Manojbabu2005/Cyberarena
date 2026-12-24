/** The real route table: guards, unknown addresses, crash screen, page titles, keyboard focus (Phase 9). */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { MemoryRouter } from "react-router-dom";

// No server in this test: every API call fails (test/setup.js), which also proves that pages survive that.
const crash = vi.hoisted(() => ({ now: false }));
vi.mock("./pages/public/Pricing", () => ({ Pricing: () => { if (crash.now) throw new Error("boom"); return <h1>Prices</h1>; } }));

import App from "./App";
import { makeStore } from "./store";
import { adminUser, studentUser } from "./test/utils";

const instructorUser = { ...studentUser, id: 3, full_name: "Ivy", roles: ["instructor"], primary_role: "instructor" };

function open(route, user = null) {
  const store = makeStore({ auth: { user, status: user ? "authenticated" : "anonymous", error: null } });
  return render(<Provider store={store}><MemoryRouter initialEntries={[route]}><App /></MemoryRouter></Provider>);
}

beforeEach(() => {
  crash.now = false;
  window.scrollTo = vi.fn();
});

describe("route table", () => {
  it("sends anonymous visitors of the app to the login page", async () => {
    open("/app/admin/users");
    expect(await screen.findByRole("heading", { name: "Welcome back" })).toBeInTheDocument();
  });

  it.each([
    ["/app/admin", studentUser], ["/app/admin/users", studentUser], ["/app/instructor/courses", studentUser],
    ["/app/admin", instructorUser], ["/app/admin/reports", instructorUser],
  ])("refuses %s without the role", async (route, user) => {
    open(route, user);
    expect(await screen.findByRole("heading", { name: "Access denied" })).toBeInTheDocument();
  });

  it("opens staff pages for the right role", async () => {
    open("/app/admin/users", adminUser);
    expect(await screen.findByRole("heading", { level: 1, name: /user/i }, { timeout: 10000 })).toBeInTheDocument();
  });

  it("says so when an address does not exist, inside and outside the app", async () => {
    const { unmount } = open("/no-such-page");
    expect(await screen.findByRole("heading", { name: "Page not found" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Go to the start page" })).toHaveAttribute("href", "/");
    unmount();
    open("/app/student/no-such-page", studentUser);
    expect(await screen.findByRole("heading", { name: "Page not found" })).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: "" })).toBeInTheDocument(); // the menu is still there
  });
});

describe("crash screen", () => {
  it("keeps the rest of the site usable and recovers on the next page", async () => {
    const silence = vi.spyOn(console, "error").mockImplementation(() => {});
    crash.now = true;
    open("/pricing");
    expect(await screen.findByRole("heading", { name: "Something went wrong" })).toBeInTheDocument();
    await userEvent.click(screen.getAllByRole("link", { name: "About" })[0]);
    await waitFor(() => expect(screen.queryByText("Something went wrong")).not.toBeInTheDocument());
    silence.mockRestore();
  });
});

describe("page changes", () => {
  it("names the tab, starts at the top and moves the focus to the new content", async () => {
    open("/");
    await userEvent.click(screen.getAllByRole("link", { name: "Pricing" })[0]);
    expect(await screen.findByRole("heading", { name: "Prices" })).toBeInTheDocument();
    await waitFor(() => expect(document.title).toBe("Prices | CyberArena"));
    expect(window.scrollTo).toHaveBeenCalledWith(0, 0);
    expect(document.activeElement).toBe(screen.getByRole("main"));
  });

  it("offers a link that jumps over the menu", () => {
    open("/");
    const link = screen.getByRole("link", { name: "Skip to main content" });
    expect(document.querySelector(link.getAttribute("href"))).toBe(screen.getByRole("main"));
  });
});
