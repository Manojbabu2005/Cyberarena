/**
 * FILE: frontend/vite.config.js
 *
 * PURPOSE:
 *   Vite dev server + build config, and Vitest test config.
 *   The dev server proxies /api to Flask, so the browser sees one origin
 *   (localhost:5173) and the SameSite=Strict refresh cookie just works.
 */
import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const proxyTarget = env.VITE_BACKEND_PROXY_TARGET || "http://localhost:5000";

  return {
    plugins: [react()],
    test: {
      environment: "jsdom",
      // UI tests with userEvent can exceed the 5 s default on a busy machine.
      testTimeout: 15000,
      globals: true,
      setupFiles: "./src/test/setup.js",
      css: false,
    },
    server: {
      port: 5173,
      strictPort: true,
      proxy: {
        "/api": {
          target: proxyTarget,
          changeOrigin: true,
          ws: true, // the lab terminal is a WebSocket
        },
      },
    },
  };
});
