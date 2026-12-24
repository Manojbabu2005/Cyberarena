/**
 * FILE: src/test/setup.js
 * PURPOSE: Vitest global setup — adds jest-dom matchers (toBeInTheDocument, ...)
 * and cleans the DOM + cookies between tests. Blocks real HTTP requests: a test
 * must not depend on what happens to run on this computer.
 */
import "@testing-library/jest-dom/vitest";
import axios from "axios";
import { afterEach } from "vitest";
import { cleanup } from "@testing-library/react";

axios.defaults.adapter = async (config) => {
  throw new axios.AxiosError(`No network in tests: ${config.url}`, "ERR_NETWORK", config);
};

afterEach(() => {
  cleanup();
  document.cookie.split("; ").forEach((c) => {
    const name = c.split("=")[0];
    if (name) document.cookie = `${name}=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/`;
  });
});
