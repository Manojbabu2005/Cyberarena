/**
 * FILE: src/components/analytics/Charts.test.jsx
 * PURPOSE: Tests for the bar and line charts: values, empty data and the table view.
 */
import { describe, expect, it } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { niceMax, toBuckets, TrendChart } from "./Charts";

const series = (n, count = () => 1) => Array.from({ length: n }, (_, i) => ({ date: new Date(Date.UTC(2026, 0, 1 + i)).toISOString().slice(0, 10), count: count(i) }));

describe("TrendChart", () => {
  it("groups long periods without losing anything", () => {
    for (const [n, bars] of [[7, 7], [30, 30], [90, 13], [365, 12]]) {
      const buckets = toBuckets(series(n));
      expect(buckets).toHaveLength(bars);
      expect(buckets.reduce((sum, b) => sum + b.count, 0)).toBe(n);
    }
  });

  it("uses round axis values", () => {
    expect([0, 1, 3, 7, 11, 480].map(niceMax)).toEqual([1, 1, 5, 10, 20, 500]);
  });

  it("can be read with the keyboard and says when there is no data", () => {
    const { rerender } = render(<TrendChart series={series(7, (i) => i)} label="Enrolments" unit="enrolments" />);
    expect(screen.getByText("21")).toBeInTheDocument();
    const plot = screen.getByRole("group", { name: /Enrolments/ });
    fireEvent.keyDown(plot, { key: "ArrowLeft" });
    expect(document.querySelector(".ca-chart__readout").textContent).toMatch(/^6 /);
    fireEvent.keyDown(plot, { key: "ArrowLeft" });
    expect(document.querySelector(".ca-chart__readout").textContent).toMatch(/^5 /);
    rerender(<TrendChart series={series(7, () => 0)} label="Enrolments" unit="enrolments" />);
    expect(screen.getByText("No enrolments in this period.")).toBeInTheDocument();
  });
});
