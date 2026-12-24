/**
 * FILE: src/components/learning/Markdown.test.jsx
 * PURPOSE: Tests that Markdown is shown and that HTML or script inside it stays harmless.
 */
import { describe, expect, it } from "vitest";
import { render } from "@testing-library/react";
import { Markdown } from "./Markdown";

describe("Markdown (lesson content)", () => {
  it("renders headings, tables and code", () => {
    const { container } = render(<Markdown>{"## Title\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n```\nls -la\n```"}</Markdown>);
    expect(container.querySelector("h2").textContent).toBe("Title");
    expect(container.querySelector("table")).not.toBeNull();
    expect(container.querySelector("pre code").textContent).toContain("ls -la");
  });

  it("does not render raw HTML or javascript: links (XSS protection)", () => {
    const { container } = render(
      <Markdown>{'<script>window.hacked = true</script><img src=x onerror="window.hacked=true">\n\n[click](javascript:alert(1))'}</Markdown>
    );
    expect(container.querySelector("script")).toBeNull();
    expect(container.querySelector("img[onerror]")).toBeNull();
    const link = container.querySelector("a");
    expect(link.getAttribute("href") || "").not.toMatch(/^javascript:/i);
    expect(window.hacked).toBeUndefined();
  });

  it("opens links in a new tab without opener access", () => {
    const { container } = render(<Markdown>{"[RFC](https://www.rfc-editor.org/rfc/rfc1918)"}</Markdown>);
    const link = container.querySelector("a");
    expect(link.getAttribute("target")).toBe("_blank");
    expect(link.getAttribute("rel")).toBe("noopener noreferrer");
  });
});
