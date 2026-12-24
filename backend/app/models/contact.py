"""
FILE: app/models/contact.py

PURPOSE:
    Messages sent with the public contact form (spec page 6, table 29).

PRIVACY:
    Name and e-mail address belong to people who may have no account. Only
    admins can read them, and an admin can delete a message for good.

CONNECTIONS:
    services/contact_service.py (rules), api/contact/routes.py (endpoints),
    frontend pages/public/Contact.jsx and pages/admin/ContactMessages.jsx.
"""
from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db
from app.utils.time import iso, utcnow


class ContactSubject:
    LABELS = {
        "general": "General question",
        "account": "Account support",
        "content": "Course, lab or challenge",
        "bug": "Bug report",
    }


class ContactStatus:
    NEW = "new"
    HANDLED = "handled"
    ALL = (NEW, HANDLED)


class ContactMessage(db.Model):
    __tablename__ = "contact_messages"
    __table_args__ = (Index("ix_contact_messages_status_created", "status", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[str] = mapped_column(String(20), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=ContactStatus.NEW)
    handled_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    handled_at = mapped_column(DateTime(timezone=True))
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    handled_by = db.relationship("User", lazy="joined")

    def to_dict(self) -> dict:
        return {
            "id": self.id, "name": self.name, "email": self.email,
            "subject": self.subject, "subject_label": ContactSubject.LABELS.get(self.subject, self.subject),
            "message": self.message, "status": self.status,
            "handled_by": self.handled_by.full_name if self.handled_by else None,
            "handled_at": iso(self.handled_at), "created_at": iso(self.created_at),
        }
