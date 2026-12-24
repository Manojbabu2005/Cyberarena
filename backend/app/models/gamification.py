"""
FILE: app/models/gamification.py

PURPOSE:
    Phase 8 tables (spec 8.3 and Part 13):

      achievements ──< user_achievements >── users
      certificates >── users, courses
      announcements >── users (author), courses (optional)

KEY CONCEPTS:
    * An achievement is "metric >= threshold". The metrics are a fixed list
      (Metric) that achievement_service counts from real rows, so an admin can
      invent new badges but not new, unmeasurable rules.
    * UNIQUE(user, achievement) and UNIQUE(user, course) make a second badge or
      certificate impossible even when two requests race.
    * A certificate keeps a copy of the names as they were on the day it was
      issued: renaming the course later must not change it.
    * Levels are not stored. They are calculated from the points ledger.

CONNECTIONS:
    services/achievement_service.py, certificate_service.py,
    announcement_service.py; api/gamification, api/manage/gamification_routes.py.
"""
from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.utils.time import utcnow


class Metric:
    """What an achievement can measure (key -> label shown to admins)."""

    LABELS = {
        "lessons_completed": "Lessons completed",
        "quizzes_passed": "Quizzes passed",
        "perfect_quizzes": "Quizzes with a score of 100%",
        "courses_completed": "Courses completed",
        "challenges_solved": "CTF challenges solved",
        "challenge_categories": "CTF categories with a solved challenge",
        "labs_completed": "Virtual labs completed",
        "streak_days": "Longest learning streak (days)",
        "points_earned": "Points from challenges and labs",
    }


class BadgeCategory:
    LABELS = {"learning": "Learning", "ctf": "CTF", "labs": "Virtual labs", "streak": "Streaks", "milestone": "Milestones"}


class Achievement(db.Model):
    __tablename__ = "achievements"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    category: Mapped[str] = mapped_column(String(20), nullable=False)
    metric: Mapped[str] = mapped_column(String(40), nullable=False)
    threshold: Mapped[int] = mapped_column(Integer, nullable=False)
    points: Mapped[int] = mapped_column(Integer, nullable=False, default=0)  # bonus, paid through the ledger
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class UserAchievement(db.Model):
    __tablename__ = "user_achievements"
    __table_args__ = (UniqueConstraint("user_id", "achievement_id", name="uq_user_achievement"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    achievement_id: Mapped[int] = mapped_column(ForeignKey("achievements.id", ondelete="RESTRICT"), nullable=False, index=True)
    value: Mapped[int] = mapped_column(Integer, nullable=False)  # the measured number at that moment
    earned_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    achievement = relationship("Achievement", lazy="joined")


class Certificate(db.Model):
    __tablename__ = "certificates"
    __table_args__ = (UniqueConstraint("user_id", "course_id", name="uq_certificate_user_course"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(24), unique=True, nullable=False)  # random, printed on the certificate
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    course_id: Mapped[int | None] = mapped_column(ForeignKey("courses.id", ondelete="SET NULL"), index=True)
    learner_name: Mapped[str] = mapped_column(String(120), nullable=False)
    course_title: Mapped[str] = mapped_column(String(160), nullable=False)
    instructor_name: Mapped[str | None] = mapped_column(String(120))
    completed_at = mapped_column(DateTime(timezone=True), nullable=False)
    issued_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    revoked_at = mapped_column(DateTime(timezone=True))
    revoked_reason: Mapped[str | None] = mapped_column(String(300))


class Audience:
    EVERYONE, STUDENTS, INSTRUCTORS, COURSE = "everyone", "students", "instructors", "course"
    LABELS = {EVERYONE: "Everyone", STUDENTS: "Students", INSTRUCTORS: "Instructors", COURSE: "Learners of one course"}


class AnnouncementStatus:
    DRAFT, PUBLISHED, WITHDRAWN = "draft", "published", "withdrawn"


class Announcement(db.Model):
    __tablename__ = "announcements"
    __table_args__ = (Index("ix_announcements_status_published", "status", "published_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(140), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)  # Markdown
    audience: Mapped[str] = mapped_column(String(20), nullable=False)
    course_id: Mapped[int | None] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=AnnouncementStatus.DRAFT)
    author_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    published_at = mapped_column(DateTime(timezone=True))
    expires_at = mapped_column(DateTime(timezone=True))
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    course = relationship("Course", lazy="joined")
    author = relationship("User", lazy="joined")
