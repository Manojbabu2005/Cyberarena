/**
 * FILE: src/components/ui/EmptyState.jsx
 * PURPOSE: Consistent "nothing here yet" panel with an optional action.
 */
import { Inbox } from "lucide-react";

export function EmptyState({ icon: Icon = Inbox, title, children, action }) {
  return (
    <div className="ca-empty">
      <Icon size={32} aria-hidden="true" />
      <p className="ca-empty__title">{title}</p>
      {children && <p>{children}</p>}
      {action}
    </div>
  );
}
