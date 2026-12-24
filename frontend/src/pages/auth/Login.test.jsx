/**
 * FILE: src/pages/auth/Login.test.jsx
 * PURPOSE: Tests for the login form: success, wrong password, unverified e-mail.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route } from "react-router-dom";

vi.mock("../../services/authService", () => ({
  authService: { login: vi.fn(), resendVerification: vi.fn(), refresh: vi.fn(), logout: vi.fn() },
}));

import { authService } from "../../services/authService";
import { getAccessToken, setAccessToken } from "../../services/apiClient";
import { Login } from "./Login";
import { renderWithProviders, studentUser } from "../../test/utils";

const anonymous = { auth: { user: null, status: "anonymous", error: null } };
const dashboard = <Route path="/app/student" element={<div>student dashboard</div>} />;

async function fillAndSubmit() {
  const user = userEvent.setup();
  await user.type(screen.getByLabelText(/email/i), "s@example.com");
  await user.type(screen.getByLabelText(/^password/i), "Str0ngPassw0rd");
  await user.click(screen.getByRole("button", { name: /log in/i }));
}

describe("Login page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    setAccessToken(null);
  });

  it("logs in, keeps the token in memory and navigates to the dashboard", async () => {
    authService.login.mockResolvedValue({ access_token: "jwt-123", user: studentUser });
    const { store } = renderWithProviders(<Login />, { route: "/login", path: "/login", preloadedState: anonymous, extraRoutes: dashboard });
    await fillAndSubmit();
    expect(await screen.findByText("student dashboard")).toBeInTheDocument();
    expect(authService.login).toHaveBeenCalledWith({ email: "s@example.com", password: "Str0ngPassw0rd", remember: false });
    expect(getAccessToken()).toBe("jwt-123");
    expect(store.getState().auth.user.email).toBe("s@example.com");
    expect(window.localStorage.length).toBe(0);
  });

  it("shows the server error message on bad credentials", async () => {
    authService.login.mockRejectedValue({ status: 401, code: "invalid_credentials", message: "Invalid email or password." });
    renderWithProviders(<Login />, { route: "/login", path: "/login", preloadedState: anonymous });
    await fillAndSubmit();
    expect(await screen.findByText("Invalid email or password.")).toBeInTheDocument();
  });

  it("offers to resend verification for unverified accounts", async () => {
    authService.login.mockRejectedValue({ status: 403, code: "email_not_verified", message: "Please verify your e-mail address before logging in." });
    authService.resendVerification.mockResolvedValue("If an account exists for that e-mail, a message has been sent.");
    renderWithProviders(<Login />, { route: "/login", path: "/login", preloadedState: anonymous });
    await fillAndSubmit();
    const resend = await screen.findByRole("button", { name: /resend verification/i });
    await userEvent.click(resend);
    await waitFor(() => expect(authService.resendVerification).toHaveBeenCalledWith("s@example.com"));
    expect(await screen.findByText(/a message has been sent/i)).toBeInTheDocument();
  });
});
