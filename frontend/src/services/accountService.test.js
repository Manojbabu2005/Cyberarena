/**
 * FILE: src/services/accountService.test.js
 * PURPOSE: Tests for the /me API calls.
 */
import { describe, expect, it } from "vitest";
import { timeAgo } from "./accountService";

describe("timeAgo", () => {
  const now = new Date("2026-12-22T12:00:00Z").getTime();
  const ago = (ms) => new Date(now - ms).toISOString();
  it("formats recent times", () => {
    expect(timeAgo(ago(10_000), now)).toBe("just now");
    expect(timeAgo(ago(5 * 60_000), now)).toBe("5 min ago");
    expect(timeAgo(ago(3 * 3600_000), now)).toBe("3 h ago");
    expect(timeAgo(ago(24 * 3600_000), now)).toBe("yesterday");
    expect(timeAgo(ago(3 * 24 * 3600_000), now)).toBe("3 days ago");
    expect(timeAgo(null, now)).toBe("");
  });
});
