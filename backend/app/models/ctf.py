"""
FILE: app/models/ctf.py

PURPOSE:
    Capture-the-flag (CTF) tables (Phase 5, spec Part 8):

      challenges ──< challenge_hints ──< hint_unlocks >── users
          └──< challenge_submissions >── users
      points_transactions >── users       (every score change, auditable)

FLAG SECURITY (spec 8.2):
    * Only a salted, slow scrypt hash of the flag is stored (flag_hash), the
      same way passwords are stored. The plaintext flag is never returned by
      any endpoint and never sent to the frontend.
    * Correct submissions do not store the submitted text (it *is* the
      flag). Incorrect ones keep a short preview for instructors.

SCORING:
    * Points are only ever changed by inserting a PointsTransaction row; a
      user's score is SUM(amount). Nothing is updated in place, so every
      score can be audited and explained.
    * UNIQUE(user_id, reason, source_type, source_id) makes a second reward
      for the same solve impossible even if two requests race.

CONNECTIONS:
    services/ctf_service.py, services/ctf_authoring_service.py,
    services/leaderboard_service.py, api/ctf, api/manage.
"""
from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.models.learning import ContentStatus
from app.utils.time import utcnow


class CtfCategory:
    """Fixed category list from spec 8.1 (slug -> label)."""

    LABELS = {
        "linux": "Linux",
        "networking": "Networking",
        "cryptography": "Cryptography",
        "web-security": "Web security",
        "digital-forensics": "Digital forensics",
        "log-analysis": "Log analysis",
        "defensive-security": "Defensive security",
    }


class Challenge(db.Model):
    __tablename__ = "challenges"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    summary: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")  # Markdown
    category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False, default="beginner")
    points: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    flag_hash: Mapped[str | None] = mapped_column(String(255))
    flag_case_sensitive: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=ContentStatus.DRAFT.value, index=True)
    author_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    published_at = mapped_column(DateTime(timezone=True))
    deleted_at = mapped_column(DateTime(timezone=True))
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    author = relationship("User", lazy="joined")
    hints = relationship(
        "ChallengeHint", order_by="ChallengeHint.position", cascade="all, delete-orphan", lazy="selectin",
        back_populates="challenge",
    )


class ChallengeHint(db.Model):
    __tablename__ = "challenge_hints"

    id: Mapped[int] = mapped_column(primary_key=True)
    challenge_id: Mapped[int] = mapped_column(ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False, index=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    cost: Mapped[int] = mapped_column(Integer, nullable=False, default=0)  # deducted from the award when solved
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    challenge = relationship("Challenge", back_populates="hints")


class HintUnlock(db.Model):
    __tablename__ = "hint_unlocks"
    __table_args__ = (UniqueConstraint("user_id", "hint_id", name="uq_hint_unlock"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    hint_id: Mapped[int] = mapped_column(ForeignKey("challenge_hints.id", ondelete="CASCADE"), nullable=False, index=True)
    unlocked_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class ChallengeSubmission(db.Model):
    __tablename__ = "challenge_submissions"
    __table_args__ = (Index("ix_challenge_submissions_user_challenge", "user_id", "challenge_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    challenge_id: Mapped[int] = mapped_column(ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False, index=True)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    # Only for wrong answers (a correct one would be the flag itself).
    submitted_preview: Mapped[str | None] = mapped_column(String(120))
    points_awarded: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)


class PointsTransaction(db.Model):
    __tablename__ = "points_transactions"
    __table_args__ = (
        UniqueConstraint("user_id", "reason", "source_type", "source_id", name="uq_points_once_per_source"),
        Index("ix_points_user_created", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(40), nullable=False)  # challenge_solved | admin_adjustment ...
    source_type: Mapped[str | None] = mapped_column(String(40))
    source_id: Mapped[int | None] = mapped_column(Integer)
    description: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)
