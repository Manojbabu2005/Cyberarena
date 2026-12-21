"""
FILE: app/models/audit_log.py

PURPOSE:
    ``AuditLog`` -> table ``audit_logs``: an append-only record of
    security-relevant events (logins, failed logins, role changes, password
    resets, refresh-token reuse, account (de)activation).

WHY IT EXISTS:
    Spec Part 12 #16 (audit logging). When something goes wrong you need to
    answer "who did what, to whom, when and from where".

USED BY:
    services/audit_service.py (writes), api/admin/routes.py (reads).

NOTE:
    ``actor_id`` uses ON DELETE SET NULL so history survives user removal.
    ``details`` must never contain passwords or raw tokens.
"""
from sqlalchemy import JSON, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db
from app.utils.time import iso, utcnow


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    target_type: Mapped[str | None] = mapped_column(String(32))
    target_id: Mapped[str | None] = mapped_column(String(64))
    ip_address: Mapped[str | None] = mapped_column(String(45))
    user_agent: Mapped[str | None] = mapped_column(String(255))
    details = mapped_column(JSON, nullable=False, default=dict)
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "actor_id": self.actor_id,
            "action": self.action,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "ip_address": self.ip_address,
            "details": self.details or {},
            "created_at": iso(self.created_at),
        }
