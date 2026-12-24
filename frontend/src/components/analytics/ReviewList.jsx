/**
 * FILE: src/components/analytics/ReviewList.jsx
 * PURPOSE: Content that waits for a review or for changes, with a link to the
 * right editor (Phase 7). Used by the instructor and admin dashboards.
 */
import { Link } from "react-router-dom";

import { Badge } from "../ui";
import { timeAgo } from "../../services/accountService";
import { StatusBadge } from "../../pages/shared/ChallengeManagement";

export function ReviewList({ items, emptyText, showAuthor = false }) {
  if (items.length === 0) return <p className="ca-chart__empty">{emptyText}</p>;
  return (
    <ul className="ca-review-list">
      {items.map((i) => (
        <li key={`${i.type}-${i.id}`}>
          <div><Badge variant="neutral">{i.type}</Badge> <Link to={i.link}>{i.title}</Link> {!showAuthor && <StatusBadge status={i.status} />}</div>
          <span className="ca-review-list__meta">
            {showAuthor && `${i.author || "Unknown author"} · `}{i.since ? timeAgo(i.since) : ""}{i.note ? ` — “${i.note}”` : ""}
          </span>
        </li>
      ))}
    </ul>
  );
}
