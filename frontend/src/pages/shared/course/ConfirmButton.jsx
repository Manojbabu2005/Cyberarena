/**
 * FILE: src/pages/shared/course/ConfirmButton.jsx
 *
 * PURPOSE:
 *   A delete button that asks once more in place: the first click changes the
 *   text to "Really delete?", the second one acts. Leaving the button cancels.
 */
import { useState } from "react";
import { Trash2 } from "lucide-react";

import { Button } from "../../../components/ui";

export function ConfirmButton({ label, confirmLabel = "Really delete?", onConfirm, children, disabled }) {
  const [asking, setAsking] = useState(false);
  return (
    <Button size="sm" variant={asking ? "danger" : "ghost"} disabled={disabled} aria-label={asking ? `${confirmLabel} ${label}` : label}
      onBlur={() => setAsking(false)} onClick={() => { if (asking) { setAsking(false); onConfirm(); } else setAsking(true); }}>
      <Trash2 size={14} aria-hidden="true" /> {asking ? confirmLabel : children}
    </Button>
  );
}
