import { PlaceholderSection } from "../components/ui";

/**
 * Thin wrapper around the design-system PlaceholderSection used by the many
 * foundation-phase module routes. It keeps each placeholder page file tiny and
 * consistent while the real feature modules are implemented one by one.
 */
export function Placeholder({ title, roleLabel, modulePhase, description, plannedCapabilities, children }) {
  return (
    <PlaceholderSection
      title={title}
      roleLabel={roleLabel}
      modulePhase={modulePhase}
      description={description}
      plannedCapabilities={plannedCapabilities}
    >
      {children}
    </PlaceholderSection>
  );
}