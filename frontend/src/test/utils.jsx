/**
 * FILE: src/test/utils.jsx
 * PURPOSE: renderWithProviders() — renders a component inside a real Redux
 * store and a MemoryRouter, so tests exercise the same wiring as the app.
 */
import { render } from "@testing-library/react";
import { Provider } from "react-redux";
import { MemoryRouter, Route, Routes } from "react-router-dom";

import { makeStore } from "../store";

export function renderWithProviders(ui, { preloadedState, route = "/", path = "*", extraRoutes = null } = {}) {
  const store = makeStore(preloadedState);
  const result = render(
    <Provider store={store}>
      <MemoryRouter initialEntries={[route]} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <Routes>
          <Route path={path} element={ui} />
          {extraRoutes}
        </Routes>
      </MemoryRouter>
    </Provider>
  );
  return { store, ...result };
}

export const studentUser = { id: 1, email: "s@example.com", full_name: "Sam Student", roles: ["student"], primary_role: "student" };
export const adminUser = { id: 2, email: "a@example.com", full_name: "Ada Admin", roles: ["admin", "student"], primary_role: "admin" };
