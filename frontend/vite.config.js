/**
 * FILE: frontend/vite.config.js
 *
 * PURPOSE:
 *   Vite dev server + build config, and Vitest test config.
 *   The dev server proxies /api to Flask, so the browser sees one origin
 *   (localhost:5173) and the SameSite=Strict refresh cookie just works.
 *
 * CONTENT SECURITY POLICY:
 *   The production build carries a policy that tells the browser to run only
 *   our own script files. If an XSS bug slipped in, an injected script would
 *   still be blocked. The dev server needs inline scripts, so it has none.
 *   Try it with `npm run build` and `npm run preview`.
 */
import { fileURLToPath } from "node:url";

import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

function contentSecurityPolicy(apiBase = "") {
  const api = /^https?:/.test(apiBase) ? ` ${new URL(apiBase).origin}` : "";
  const policy = [
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com", // xterm.js writes <style> elements
    "font-src 'self' https://fonts.gstatic.com",
    `img-src 'self' data: blob: https:${api}`,
    `connect-src 'self'${api}`,
    "frame-src https://www.youtube-nocookie.com https://player.vimeo.com",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
  ].join("; ");
  return {
    name: "ca-content-security-policy",
    apply: "build",
    transformIndexHtml: () => [{ tag: "meta", attrs: { "http-equiv": "Content-Security-Policy", content: policy }, injectTo: "head-prepend" }],
  };
}

// The one .env file is in the repository root. Only VITE_* values reach the browser.
const ENV_DIR = fileURLToPath(new URL("..", import.meta.url));

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, ENV_DIR, "");
  const proxyTarget = env.VITE_BACKEND_PROXY_TARGET || "http://localhost:5000";

  return {
    envDir: ENV_DIR,
    plugins: [react(), contentSecurityPolicy(env.VITE_API_BASE_URL)],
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
