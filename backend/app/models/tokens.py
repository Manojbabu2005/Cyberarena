"""
FILE: app/models/tokens.py

PURPOSE:
    Server-side records for the three kinds of security tokens:
      * ``RefreshToken``            -> table ``refresh_tokens``
      * ``EmailVerificationToken``  -> table ``email_verification_tokens``
      * ``PasswordResetToken``      -> table ``password_reset_tokens``

WHY IT EXISTS:
    Stateless JWTs cannot be revoked. Refresh tokens are therefore *opaque*
    random strings whose SHA-256 hash is stored here, which lets the server
    rotate them, revoke them, list a user's sessions and detect token theft.

SECURITY RULES ENFORCED BY THIS DESIGN:
    * Only ``token_hash`` is stored — a database leak does not leak usable tokens.
    * ``family_id`` groups every token produced by rotation from one login.
      If an already-rotated token is presented again, the whole family is
      revoked (refresh-token reuse detection).
    * One-time tokens have ``expires_at`` and ``used_at`` (single use).

USED BY:
    services/token_service.py, services/auth_service.py.
"""
from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.utils.time import utcnow


class RefreshToken(db.Model):
    __tablename__ = "refresh_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    family_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    remember: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    expires_at = mapped_column(DateTime(timezone=True), nullable=False)
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    revoked_at = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_reason: Mapped[str | None] = mapped_column(String(32))
    replaced_by_id: Mapped[int | None] = mapped_column(ForeignKey("refresh_tokens.id", ondelete="SET NULL"))
    user_agent: Mapped[str | None] = mapped_column(String(255))
    ip_address: Mapped[str | None] = mapped_column(String(45))

    user = relationship("User")


class _OneTimeTokenMixin:
    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    expires_at = mapped_column(DateTime(timezone=True), nullable=False)
    used_at = mapped_column(DateTime(timezone=True), nullable=True)
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class EmailVerificationToken(_OneTimeTokenMixin, db.Model):
    __tablename__ = "email_verification_tokens"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    user = relationship("User")


class PasswordResetToken(_OneTimeTokenMixin, db.Model):
    __tablename__ = "password_reset_tokens"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    user = relationship("User")
