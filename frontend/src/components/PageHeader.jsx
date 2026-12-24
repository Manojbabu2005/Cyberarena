/**
 * FILE: src/components/PageHeader.jsx
 * PURPOSE: Title block at the top of a page. It renders the only <h1>; the browser tab
 * title is taken from it (layout/RoutedPage.jsx), so every page needs exactly one.
 * USED BY: pages/admin/AchievementAdmin.jsx, pages/admin/ContactMessages.jsx, pages/admin/Dashboard.jsx, pages/admin/ReportsAnalytics.jsx and 28 more.
 */
import "./PageHeader.css";

export function PageHeader({ eyebrow, title, description, actions }) {
  return (
    <div className="ca-section-header">
      <div>
        {eyebrow && <div className="ca-page-header__eyebrow">{eyebrow}</div>}
        <h1 className="ca-section-title">{title}</h1>
        {description && <p className="ca-section-subtitle">{description}</p>}
      </div>
      {actions && <div className="ca-page-header__actions">{actions}</div>}
    </div>
  );
}