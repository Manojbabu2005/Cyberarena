/**
 * FILE: src/components/gamification/Badges.jsx
 *
 * PURPOSE:
 *   Shared pieces for achievements (Phase 8):
 *     LevelCard   level, name and points to the next level
 *     BadgeGrid   badges, earned ones with the date, others with progress
 *   Earned / not earned is written out, never shown by colour alone.
 */
import { BookOpen, Boxes, Flag, Flame, Lock, Milestone } from "lucide-react";

import { ProgressBar } from "../ui";
import "./Gamification.css";

const ICONS = { learning: BookOpen, ctf: Flag, labs: Boxes, streak: Flame, milestone: Milestone };

export function LevelCard({ level }) {
  const missing = level.next_level_at - level.points;
  return (
    <div className="ca-level">
      <div className="ca-level__number" aria-hidden="true">{level.level}</div>
      <div className="ca-level__body">
        <strong>Level {level.level} · {level.name}</strong>
        <ProgressBar value={level.progress_percent} label="Progress to the next level" showValue={false} size="sm" />
        <span className="ca-level__meta">{level.points.toLocaleString()} points · {missing.toLocaleString()} to level {level.level + 1}</span>
      </div>
    </div>
  );
}

export function BadgeGrid({ items }) {
  return (
    <ul className="ca-badges">
      {items.map((b) => {
        const Icon = b.earned_at ? ICONS[b.category] || Milestone : Lock;
        return (
          <li key={b.id} className={`ca-badge-card ${b.earned_at ? "is-earned" : ""}`}>
            <span className="ca-badge-card__icon" aria-hidden="true"><Icon size={20} /></span>
            <div className="ca-badge-card__body">
              <strong>{b.title}</strong>
              <span>{b.description}</span>
              {b.earned_at ? (
                <span className="ca-badge-card__meta">Earned {new Date(b.earned_at).toLocaleDateString()}{b.points > 0 && ` · +${b.points} points`}</span>
              ) : (
                <>
                  <ProgressBar value={b.progress_percent} label={`${b.title} progress`} showValue={false} size="sm" />
                  <span className="ca-badge-card__meta">{b.value} of {b.threshold}{b.points > 0 && ` · worth ${b.points} points`}</span>
                </>
              )}
            </div>
          </li>
        );
      })}
    </ul>
  );
}
