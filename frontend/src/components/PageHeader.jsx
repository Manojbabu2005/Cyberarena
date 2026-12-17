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