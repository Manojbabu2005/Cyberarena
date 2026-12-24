/**
 * FILE: src/pages/auth/Register.test.jsx
 * PURPOSE: Tests for registration: password rules, server errors, success message.
 */
import { describe, expect, it, vi } from "vitest";
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

vi.mock("../../services/authService", () => ({ authService: { register: vi.fn() } }));

import { authService } from "../../services/authService";
import { Register } from "./Register";
import { renderWithProviders } from "../../test/utils";

describe("Register page", () => {
  it("validates on the client before calling the API", async () => {
    renderWithProviders(<Register />);
    const user = userEvent.setup();
    await user.type(screen.getByLabelText(/full name/i), "Jo Learner");
    await user.type(screen.getByLabelText(/^email/i), "jo@example.com");
    await user.type(screen.getByLabelText(/^password/i), "password");
    await user.type(screen.getByLabelText(/confirm password/i), "different1");
    await user.click(screen.getByRole("button", { name: /create account/i }));
    expect(screen.getByText(/letter and one number/i)).toBeInTheDocument();
    expect(screen.getByText(/do not match/i)).toBeInTheDocument();
    expect(authService.register).not.toHaveBeenCalled();
  });

  it("never sends a role and shows the check-inbox screen", async () => {
    authService.register.mockResolvedValue({ user: {}, message: "Account created. Check your e-mail to verify your address." });
    renderWithProviders(<Register />);
    const user = userEvent.setup();
    await user.type(screen.getByLabelText(/full name/i), "Jo Learner");
    await user.type(screen.getByLabelText(/^email/i), "jo@example.com");
    await user.type(screen.getByLabelText(/^password/i), "Passw0rd99");
    await user.type(screen.getByLabelText(/confirm password/i), "Passw0rd99");
    await user.click(screen.getByRole("button", { name: /create account/i }));
    expect(await screen.findByText(/check your e-mail/i)).toBeInTheDocument();
    const sent = authService.register.mock.calls[0][0];
    expect(Object.keys(sent).sort()).toEqual(["confirm_password", "email", "full_name", "password"]);
  });

  it("maps backend field errors onto inputs", async () => {
    authService.register.mockRejectedValue({ status: 409, code: "validation_error", message: "Validation failed.", details: { email: ["An account with this e-mail already exists."] } });
    renderWithProviders(<Register />);
    const user = userEvent.setup();
    await user.type(screen.getByLabelText(/full name/i), "Jo Learner");
    await user.type(screen.getByLabelText(/^email/i), "jo@example.com");
    await user.type(screen.getByLabelText(/^password/i), "Passw0rd99");
    await user.type(screen.getByLabelText(/confirm password/i), "Passw0rd99");
    await user.click(screen.getByRole("button", { name: /create account/i }));
    expect(await screen.findByText(/already exists/i)).toBeInTheDocument();
  });
});
