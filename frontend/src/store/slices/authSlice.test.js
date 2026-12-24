/**
 * FILE: src/store/slices/authSlice.test.js
 * PURPOSE: Tests for the login state: sign in, refresh, sign out.
 */
import { describe, expect, it } from "vitest";
import reducer, { loginUser, logoutUser, restoreSession, sessionExpired, sessionRefreshed } from "./authSlice";

const user = { id: 1, roles: ["student"], primary_role: "student" };

describe("authSlice", () => {
  it("starts idle with no user", () => {
    expect(reducer(undefined, { type: "init" })).toEqual({ user: null, status: "idle", error: null });
  });

  it("restoreSession pending -> restoring, fulfilled -> authenticated", () => {
    let state = reducer(undefined, { type: restoreSession.pending.type });
    expect(state.status).toBe("restoring");
    state = reducer(state, { type: restoreSession.fulfilled.type, payload: user });
    expect(state).toMatchObject({ status: "authenticated", user });
  });

  it("restoreSession rejected -> anonymous", () => {
    const state = reducer(undefined, { type: restoreSession.rejected.type });
    expect(state).toMatchObject({ status: "anonymous", user: null });
  });

  it("stores login errors without a user", () => {
    const state = reducer(undefined, { type: loginUser.rejected.type, payload: { code: "invalid_credentials", message: "bad" } });
    expect(state.user).toBeNull();
    expect(state.error.code).toBe("invalid_credentials");
  });

  it("logout and sessionExpired clear the user", () => {
    const authed = reducer(undefined, sessionRefreshed(user));
    expect(reducer(authed, { type: logoutUser.fulfilled.type }).user).toBeNull();
    expect(reducer(authed, sessionExpired()).status).toBe("anonymous");
  });
});
