import { Alert } from "./Alert";
import { Badge } from "./Badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "./Card";
import "./PlaceholderSection.css";

export function PlaceholderSection({
  title,
  roleLabel,
  modulePhase,
  description,
  plannedCapabilities = [],
  children,
}) {
  return (
    <div className="ca-page-stack">
      <div className="ca-placeholder-hero">
        <div className="ca-placeholder-hero__top">
          <div>
            <h1 className="ca-placeholder-hero__title">{title}</h1>
            <p className="ca-placeholder-hero__desc">{description}</p>
          </div>
          <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
            <Badge variant="blue">{roleLabel}</Badge>
            <Badge variant="warning" dot>
              Placeholder · {modulePhase}
            </Badge>
          </div>
        </div>
        <Alert variant="info" title="Foundation Scaffold">
          This route and UI container are wired into the CyberArena light-theme design
          system. Live backend persistence and role enforcement will be enabled in{" "}
          <strong>{modulePhase}</strong>.
        </Alert>
      </div>

      {plannedCapabilities.length > 0 && (
        <Card>
          <CardHeader>
            <div>
              <CardTitle>Planned Module Scope</CardTitle>
              <CardDescription>
                Capabilities scheduled for implementation in {modulePhase}
              </CardDescription>
            </div>
          </CardHeader>
          <CardContent>
            <ul className="ca-placeholder-list">
              {plannedCapabilities.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}

      {children}
    </div>
  );
}
