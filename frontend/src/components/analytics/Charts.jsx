/**
 * FILE: src/components/analytics/Charts.jsx
 *
 * PURPOSE:
 *   The few charts the dashboards need, built with plain HTML and CSS so no
 *   chart library is required (Phase 7):
 *     TrendChart    how many per day / week / month (one series)
 *     PeriodSelect  7, 30, 90 days or a year
 *
 * ACCESSIBILITY:
 *   Values appear on hover, with the arrow keys, and in a table under the
 *   chart. The series has one colour, so nothing depends on telling colours apart.
 */
import { useState } from "react";

import { Select } from "../ui";
import "./Charts.css";

export const PERIODS = [[7, "Last 7 days"], [30, "Last 30 days"], [90, "Last 90 days"], [365, "Last 12 months"]];

export function PeriodSelect({ value, onChange }) {
  return (
    <Select aria-label="Period" className="ca-period" value={value} onChange={(e) => onChange(Number(e.target.value))}>
      {PERIODS.map(([days, label]) => <option key={days} value={days}>{label}</option>)}
    </Select>
  );
}

const day = (iso, options = { day: "numeric", month: "short" }) => new Date(`${iso}T00:00:00`).toLocaleDateString(undefined, options);

/** Daily counts -> bars: per day up to 31 days, per week up to 120, else per calendar month. */
export function toBuckets(series) {
  if (series.length <= 31) return series.map((d) => ({ label: day(d.date), count: d.count }));
  if (series.length <= 120) {
    const weeks = [];
    for (let end = series.length; end > 0; end -= 7) {
      const part = series.slice(Math.max(0, end - 7), end);
      weeks.unshift({ label: `${day(part[0].date)} – ${day(part[part.length - 1].date)}`, short: day(part[0].date), count: part.reduce((n, d) => n + d.count, 0) });
    }
    return weeks;
  }
  const months = new Map();
  for (const d of series) months.set(d.date.slice(0, 7), (months.get(d.date.slice(0, 7)) || 0) + d.count);
  return [...months].map(([key, count]) => ({ label: day(`${key}-01`, { month: "short", year: "numeric" }), count }));
}

/** A round axis maximum: 1, 2, 5, 10, 20, 50 ... */
export function niceMax(value) {
  if (value <= 1) return 1;
  const power = 10 ** Math.floor(Math.log10(value));
  return [1, 2, 5, 10].map((step) => step * power).find((candidate) => candidate >= value);
}

export function TrendChart({ series, label, unit }) {
  const [active, setActive] = useState(null);
  const buckets = toBuckets(series);
  const total = series.reduce((sum, d) => sum + d.count, 0);
  if (total === 0) return <p className="ca-chart__empty">No {unit} in this period.</p>;
  const max = niceMax(Math.max(...buckets.map((b) => b.count)));
  const current = active === null ? null : buckets[Math.min(active, buckets.length - 1)];
  const ticks = [0, Math.floor((buckets.length - 1) / 2), buckets.length - 1];
  const onKeyDown = (e) => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
    if (!step) return;
    e.preventDefault();
    setActive((i) => Math.max(0, Math.min(buckets.length - 1, (i ?? buckets.length) + step)));
  };
  return (
    <div className="ca-chart">
      <div className="ca-chart__readout" aria-live="polite">
        {current ? <><strong>{current.count.toLocaleString()}</strong> {current.label}</> : <><strong>{total.toLocaleString()}</strong> {total === 1 ? unit.replace(/s$/, "") : unit} in total</>}
      </div>
      <div className="ca-chart__frame">
        <div className="ca-chart__axis" aria-hidden="true"><span>{max.toLocaleString()}</span><span>0</span></div>
        <div className="ca-chart__plot" role="group" aria-label={`${label}. Use the left and right arrow keys to read values.`} tabIndex={0}
          onKeyDown={onKeyDown} onMouseLeave={() => setActive(null)} onBlur={() => setActive(null)}>
          {buckets.map((b, i) => (
            <div key={b.label} className={`ca-chart__slot ${active === i ? "is-active" : ""}`} onMouseEnter={() => setActive(i)}>
              <span className="ca-chart__bar" style={{ height: `${(b.count / max) * 100}%` }} />
            </div>
          ))}
        </div>
      </div>
      <div className="ca-chart__labels" aria-hidden="true">{ticks.map((i, n) => <span key={n}>{buckets[i].short || buckets[i].label}</span>)}</div>
      <details className="ca-chart__table">
        <summary>Show as table</summary>
        <table><thead><tr><th>Period</th><th>Count</th></tr></thead>
          <tbody>{buckets.map((b) => <tr key={b.label}><td>{b.label}</td><td>{b.count}</td></tr>)}</tbody></table>
      </details>
    </div>
  );
}
