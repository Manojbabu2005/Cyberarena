"""
FILE: app/models/notification.py

PURPOSE:
    In-app notifications (spec Part 13): one row per message for one user,
    with read/unread state. Rows are created by notification_service.notify()
    from other services (enrolment, quiz results, content review …) inside
    the same database transaction as the event itself.

DELIVERY:
    In-app only. E-mail delivery of notifications is NOT implemented (only the
    account e-mails of Phase 2 are sent), and there is no real-time push: the
    frontend polls the unread count.

CONNECTIONS:
    services/notification_service.py (create/list/mark read),
    api/account/routes.py (/me/notifications), Profile.notification_prefs.
"""
from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db
from app.utils.time import iso, utcnow


class NotificationType:
    """Notification categories a user can switch on/off (see TYPES for labels)."""

    ACCOUNT = "account"
    ENROLLMENT = "enrollment"
    LESSON_COMPLETED = "lesson_completed"
    COURSE_COMPLETED = "course_completed"
    QUIZ_RESULT = "quiz_result"
    CONTENT_REVIEW = "content_review"
    CONTACT_MESSAGE = "contact_message"
    CHALLENGE_SOLVED = "challenge_solved"
    LAB_COMPLETED = "lab_completed"
    LAB_EXPIRED = "lab_expired"
    ACHIEVEMENT = "achievement"
    ANNOUNCEMENT = "announcement"
    COURSE_ANNOUNCEMENT = "course_announcement"

    # type -> (label, enabled by default)
    TYPES = {
        ACCOUNT: ("Account and security", True),
        ENROLLMENT: ("Course and path enrolment", True),
        LESSON_COMPLETED: ("Each completed lesson", False),
        COURSE_COMPLETED: ("Course completed", True),
        QUIZ_RESULT: ("Quiz results", True),
        CHALLENGE_SOLVED: ("CTF challenges solved", True),
        LAB_COMPLETED: ("Virtual labs completed", True),
        LAB_EXPIRED: ("Virtual labs that ended because time ran out", True),
        ACHIEVEMENT: ("Badges and certificates earned", True),
        ANNOUNCEMENT: ("Platform announcements", True),
        COURSE_ANNOUNCEMENT: ("Announcements from your courses", True),
        CONTENT_REVIEW: ("Course and challenge review decisions (instructors and admins)", True),
        CONTACT_MESSAGE: ("Messages from the contact form (admins)", True),
    }
    # Account notifications cannot be switched off: they may be security relevant.
    MANDATORY = {ACCOUNT}


class Notification(db.Model):
    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_user_read", "user_id", "is_read"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(40), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    body: Mapped[str | None] = mapped_column(Text)
    link: Mapped[str | None] = mapped_column(String(300))  # in-app path only, e.g. /app/student/courses/x
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    read_at = mapped_column(DateTime(timezone=True))
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type,
            "title": self.title,
            "body": self.body,
            "link": self.link,
            "is_read": self.is_read,
            "read_at": iso(self.read_at),
            "created_at": iso(self.created_at),
        }
