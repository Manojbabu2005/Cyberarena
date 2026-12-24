/**
 * FILE: src/components/ui/Tabs.jsx
 *
 * PURPOSE:
 *   A row of views inside one page (Phase 7). The page keeps the active tab,
 *   usually in the URL. `items` is [[key, label], ...].
 */
import "./Tabs.css";

export function Tabs({ items, value, onChange, label }) {
  return (
    <nav className="ca-tabs" aria-label={label}>
      {items.map(([key, text]) => (
        <button key={key} type="button" className={`ca-tabs__item ${key === value ? "is-active" : ""}`} aria-current={key === value ? "page" : undefined}
          onClick={() => key !== value && onChange(key)}>{text}</button>
      ))}
    </nav>
  );
}
