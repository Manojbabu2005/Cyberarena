/**
 * FILE: src/components/layout/navConfig.test.js
 * PURPOSE: Tests which workspace a URL belongs to and which workspaces a role may open.
 */
import { describe, expect, it } from "vitest";
import { areaFromPath, availableAreas } from "./navConfig";

describe("navConfig", () => {
  it("derives the workspace from the URL", () => {
    expect(areaFromPath("/app/admin/users")).toBe("admin");
    expect(areaFromPath("/app/instructor")).toBe("instructor");
    expect(areaFromPath("/app/labs/x")).toBe("student");
  });

  it("only offers workspaces the user's roles allow", () => {
    expect(availableAreas({ roles: ["student"] })).toEqual(["student"]);
    expect(availableAreas({ roles: ["instructor", "student"] })).toEqual(["student", "instructor"]);
    expect(availableAreas({ roles: ["admin"] })).toEqual(["student", "instructor", "admin"]);
  });
});
