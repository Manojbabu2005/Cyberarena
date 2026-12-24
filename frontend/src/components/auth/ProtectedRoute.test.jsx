/**
 * FILE: src/components/auth/ProtectedRoute.test.jsx
 * PURPOSE: Tests who may open a protected route: signed out, wrong role, right role.
 */
import { describe, expect, it } from "vitest";
import { screen } from "@testing-library/react";
import { Route } from "react-router-dom";

import { ProtectedRoute } from "./ProtectedRoute";
import { adminUser, renderWithProviders, studentUser } from "../../test/utils";

const page = <div>secret page</div>;
const loginRoute = <Route path="/login" element={<div>login page</div>} />;

describe("ProtectedRoute", () => {
  it("shows a spinner while the session is restoring", () => {
    renderWithProviders(<ProtectedRoute>{page}</ProtectedRoute>, {
      preloadedState: { auth: { user: null, status: "restoring", error: null } },
    });
    expect(screen.getByRole("status")).toHaveTextContent("Restoring your session");
  });

  it("redirects anonymous users to /login", () => {
    renderWithProviders(<ProtectedRoute>{page}</ProtectedRoute>, {
      route: "/app/student",
      path: "/app/student",
      extraRoutes: loginRoute,
      preloadedState: { auth: { user: null, status: "anonymous", error: null } },
    });
    expect(screen.getByText("login page")).toBeInTheDocument();
    expect(screen.queryByText("secret page")).not.toBeInTheDocument();
  });

  it("blocks a student from an admin-only route", () => {
    renderWithProviders(<ProtectedRoute roles={["admin"]}>{page}</ProtectedRoute>, {
      preloadedState: { auth: { user: studentUser, status: "authenticated", error: null } },
    });
    expect(screen.getByRole("heading", { name: "Access denied" })).toBeInTheDocument();
    expect(screen.queryByText("secret page")).not.toBeInTheDocument();
  });

  it("allows an admin into an admin-only route", () => {
    renderWithProviders(<ProtectedRoute roles={["admin"]}>{page}</ProtectedRoute>, {
      preloadedState: { auth: { user: adminUser, status: "authenticated", error: null } },
    });
    expect(screen.getByText("secret page")).toBeInTheDocument();
  });
});
