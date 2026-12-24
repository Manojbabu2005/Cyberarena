/**
 * FILE: src/services/apiClient.test.js
 * PURPOSE: Tests the API client: the token header, one shared refresh for several
 * expired requests, and readable error objects.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import apiClient, { getAccessToken, registerSessionHandlers, setAccessToken } from "./apiClient";

/**
 * A fake Axios adapter: lets each test decide the server's reply without a network.
 */
function fakeServer(handler) {
  apiClient.defaults.adapter = async (config) => {
    const { status, data } = await handler(config);
    const response = { status, data, headers: {}, config, statusText: String(status) };
    if (status >= 400) {
      const error = new Error(`HTTP ${status}`);
      error.response = response;
      error.config = config;
      throw error;
    }
    return response;
  };
}

const ok = (data) => ({ status: 200, data: { success: true, message: "ok", data } });
const fail = (status, code) => ({ status, data: { success: false, message: code, error: { code, status } } });

describe("apiClient", () => {
  const originalAdapter = apiClient.defaults.adapter;
  beforeEach(() => setAccessToken(null));
  afterEach(() => {
    apiClient.defaults.adapter = originalAdapter;
  });

  it("attaches the bearer token and the CSRF header on unsafe methods", async () => {
    document.cookie = "ca_csrf=csrf-value; path=/";
    setAccessToken("abc");
    const seen = [];
    fakeServer((config) => {
      seen.push(config);
      return ok({});
    });
    await apiClient.get("/x");
    await apiClient.post("/y", {});
    expect(seen[0].headers.Authorization).toBe("Bearer abc");
    expect(seen[0].headers["X-CSRF-Token"]).toBeUndefined();
    expect(seen[1].headers["X-CSRF-Token"]).toBe("csrf-value");
  });

  it("refreshes once for concurrent 401s and retries the requests", async () => {
    setAccessToken("old");
    let refreshCalls = 0;
    const onSessionRefreshed = vi.fn();
    registerSessionHandlers({ onSessionRefreshed, onSessionExpired: vi.fn() });
    fakeServer(async (config) => {
      if (config.url === "/auth/refresh") {
        refreshCalls += 1;
        await new Promise((r) => setTimeout(r, 10));
        return ok({ access_token: "new", user: { id: 1 } });
      }
      return config.headers.Authorization === "Bearer new" ? ok({ url: config.url }) : fail(401, "token_expired");
    });
    const [a, b] = await Promise.all([apiClient.get("/a"), apiClient.get("/b")]);
    expect(a.data.data.url).toBe("/a");
    expect(b.data.data.url).toBe("/b");
    expect(refreshCalls).toBe(1);
    expect(getAccessToken()).toBe("new");
    expect(onSessionRefreshed).toHaveBeenCalledTimes(1);
  });

  it("expires the session when refresh fails", async () => {
    setAccessToken("old");
    const onSessionExpired = vi.fn();
    registerSessionHandlers({ onSessionRefreshed: vi.fn(), onSessionExpired });
    fakeServer((config) => (config.url === "/auth/refresh" ? fail(401, "invalid_refresh_token") : fail(401, "token_expired")));
    await expect(apiClient.get("/a")).rejects.toMatchObject({ status: 401, code: "token_expired" });
    expect(onSessionExpired).toHaveBeenCalled();
    expect(getAccessToken()).toBeNull();
  });

  it("does not try to refresh on 403 forbidden", async () => {
    let refreshCalls = 0;
    fakeServer((config) => {
      if (config.url === "/auth/refresh") refreshCalls += 1;
      return fail(403, "forbidden");
    });
    await expect(apiClient.get("/admin/users")).rejects.toMatchObject({ status: 403, code: "forbidden" });
    expect(refreshCalls).toBe(0);
  });
});
