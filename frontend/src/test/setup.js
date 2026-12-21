/**
 * FILE: src/test/setup.js
 * PURPOSE: Vitest global setup — adds jest-dom matchers (toBeInTheDocument, ...)
 * and cleans the DOM + cookies between tests.
 */
import "@testing-library/jest-dom/vitest";
import { afterEach } from "vitest";
import { cleanup } from "@testing-library/react";

afterEach(() => {
  cleanup();
  document.cookie.split("; ").forEach((c) => {
    const name = c.split("=")[0];
    if (name) document.cookie = `${name}=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/`;
  });
});
