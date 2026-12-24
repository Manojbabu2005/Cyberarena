/**
 * FILE: src/components/ui/StatCard.jsx
 * PURPOSE: One number with a label. Pass real values from the API, never examples.
 * USED BY: every page, through components/ui/index.js.
 */
import "./StatCard.css";

export function StatCard({ label, value, caption, icon: Icon, bars = [] }) {
  return (
    <div className="ca-stat-card">
      <div className="ca-stat-card__top">
        <span className="ca-stat-card__label">{label}</span>
        {Icon && (
          <span className="ca-stat-card__icon" aria-hidden="true">
            <Icon size={17} />
          </span>
        )}
      </div>
      <div className="ca-stat-card__value">{value}</div>
      {bars.length > 0 && (
        <div className="ca-stat-card__bars" aria-hidden="true">
          {bars.map((pct, index) => (
            <div
              key={index}
              className={`ca-stat-card__bar ${
                index === bars.length - 1 ? "ca-stat-card__bar--active" : ""
              }`}
              style={{ height: `${Math.max(15, Math.min(100, pct))}%` }}
            />
          ))}
        </div>
      )}
      {caption && <div className="ca-stat-card__meta">{caption}</div>}
    </div>
  );
}
