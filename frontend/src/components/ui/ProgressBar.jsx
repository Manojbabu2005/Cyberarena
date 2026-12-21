/**
 * FILE: src/components/ui/ProgressBar.jsx
 * PURPOSE: Accessible progress bar (role="progressbar" with aria values).
 */
import "./ProgressBar.css";

export function ProgressBar({ value = 0, label = "Progress", showValue = true, size = "md" }) {
  const pct = Math.max(0, Math.min(100, Math.round(value)));
  return (
    <div className={`ca-progress ca-progress--${size}`}>
      <div className="ca-progress__track" role="progressbar" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct}>
        <div className="ca-progress__fill" style={{ width: `${pct}%` }} />
      </div>
      {showValue && <span className="ca-progress__value">{pct}%</span>}
    </div>
  );
}
