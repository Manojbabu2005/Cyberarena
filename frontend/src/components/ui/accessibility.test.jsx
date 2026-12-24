/** Keyboard and screen-reader behaviour of shared components, plus an automatic check with axe-core (Phase 9). */
import { useState } from "react";
import axe from "axe-core";
import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { renderWithProviders, studentUser } from "../../test/utils";
import { Sidebar } from "../layout/Sidebar";
import { Login } from "../../pages/auth/Login";
import { NotFound } from "../../pages/NotFound";
import { FormField, Input } from "./FormElements";
import { Modal } from "./Modal";

/** Colour contrast needs a real browser; it was checked there (docs/TESTING_REPORT.md). */
async function problems(container) {
  const result = await axe.run(container, { rules: { "color-contrast": { enabled: false }, region: { enabled: false } } });
  return result.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.html).join(" | ")}`);
}

function Dialog() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" onClick={() => setOpen(true)}>Open</button>
      <Modal open={open} onClose={() => setOpen(false)} title="Sure?" footer={<button type="button">Yes</button>}>Text</Modal>
    </>
  );
}

describe("Modal", () => {
  it("takes the focus, keeps Tab inside and gives the focus back", async () => {
    const { container } = render(<Dialog />);
    await userEvent.click(screen.getByRole("button", { name: "Open" }));
    const dialog = screen.getByRole("dialog", { name: "Sure?" });
    expect(dialog).toHaveFocus();
    expect(await problems(container)).toEqual([]);
    const close = screen.getByRole("button", { name: "Close modal" });
    const yes = screen.getByRole("button", { name: "Yes" });
    await userEvent.tab();
    expect(close).toHaveFocus();
    await userEvent.tab();
    expect(yes).toHaveFocus();
    await userEvent.tab();
    expect(close).toHaveFocus();
    await userEvent.tab({ shift: true });
    expect(yes).toHaveFocus();
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Open" })).toHaveFocus();
  });

  it("does not take the focus again while somebody types in it", async () => {
    function WithInput() {
      const [value, setValue] = useState("");
      return <Modal open onClose={() => {}} title="Profile"><input aria-label="Name" value={value} onChange={(e) => setValue(e.target.value)} /></Modal>;
    }
    render(<WithInput />);
    await userEvent.type(screen.getByLabelText("Name"), "Ada");
    expect(screen.getByLabelText("Name")).toHaveValue("Ada");
    expect(screen.getByLabelText("Name")).toHaveFocus();
  });
});

describe("FormField", () => {
  it("connects the error message with the field", () => {
    render(<FormField id="mail" label="Email" required error="Not a valid address."><Input id="mail" /></FormField>);
    const input = screen.getByRole("textbox", { name: "Email" });
    expect(input).toBeInvalid();
    expect(input).toHaveAccessibleDescription("Not a valid address.");
  });
});

describe("axe finds no problems in", () => {
  const state = (collapsed) => ({ auth: { user: studentUser, status: "authenticated", error: null }, ui: { sidebarCollapsed: collapsed, mobileSidebarOpen: false, toasts: [] } });

  it.each([[false], [true]])("the sidebar (collapsed: %s)", async (collapsed) => {
    const { container } = renderWithProviders(<Sidebar />, { preloadedState: state(collapsed), route: "/app/student" });
    expect(screen.getByRole("button", { name: "Sign out" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Dashboard" })).toHaveAttribute("aria-current", "page");
    expect(await problems(container)).toEqual([]);
  });

  it("the login and not-found pages", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    const login = renderWithProviders(<Login />, { preloadedState: { auth: { user: null, status: "anonymous", error: null } } });
    expect(await problems(login.container)).toEqual([]);
    login.unmount();
    expect(await problems(renderWithProviders(<NotFound />).container)).toEqual([]);
  });
});
