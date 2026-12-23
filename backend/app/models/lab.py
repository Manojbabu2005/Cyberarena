"""
FILE: app/models/lab.py

PURPOSE:
    Virtual lab tables (Phase 6, spec Part 7):

      labs ──< lab_tasks
        └──< lab_sessions >── users
                ├──< lab_machines          containers of that session
                ├──< lab_task_attempts     answers, right and wrong
                ├──< lab_session_events    started / reset / expired ...
                └──< lab_terminal_tickets  one-time WebSocket tickets

KEY RULES ENFORCED BY THE DATABASE:
    * lab_sessions.active_key is "user:<id>" while a session is active and
      NULL afterwards. Its UNIQUE constraint means a user can never have two
      active sessions, even if two "start" requests race.
    * lab_terminal_tickets.token_hash is unique; only a hash is stored.

NOT IN THE DATABASE ON PURPOSE:
    Images, commands and network layout live in app/labs/templates.py. A lab
    row only names a template, so no API call can ever choose what is executed.

CONNECTIONS:
    services/lab_service.py, services/lab_terminal.py, api/labs/routes.py.
"""
import uuid

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.models.learning import ContentStatus
from app.utils.time import utcnow


class LabCategory:
    """Initial categories from spec 7.1 (slug -> label)."""

    LABELS = {
        "linux-fundamentals": "Linux fundamentals",
        "networking-fundamentals": "Networking fundamentals",
        "tcp-ip": "TCP/IP",
        "dns": "DNS",
        "http-https": "HTTP and HTTPS",
        "network-troubleshooting": "Network troubleshooting",
        "log-analysis": "Log analysis",
        "linux-security": "Linux security",
        "web-security": "Web security fundamentals",
        "blue-team": "Blue Team fundamentals",
        "defensive-security": "Defensive security",
        "digital-forensics": "Digital forensics fundamentals",
    }


class LabSessionStatus:
    PROVISIONING = "provisioning"
    RUNNING = "running"
    RESETTING = "resetting"
    STOPPING = "stopping"
    COMPLETED = "completed"  # ended with every task solved
    STOPPED = "stopped"      # ended by the student or an admin
    EXPIRED = "expired"      # time limit or idle limit reached
    FAILED = "failed"        # could not start, or the container died

    ACTIVE = (PROVISIONING, RUNNING, RESETTING, STOPPING)


class Lab(db.Model):
    __tablename__ = "labs"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    summary: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    objectives: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    prerequisites: Mapped[str] = mapped_column(Text, nullable=False, default="")
    instructions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False, default="beginner")
    estimated_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    template_key: Mapped[str] = mapped_column(String(60), nullable=False)
    # Quotas; app/labs/templates.py clamps them to hard platform maximums.
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    cpu_millis: Mapped[int] = mapped_column(Integer, nullable=False, default=500)
    memory_mb: Mapped[int] = mapped_column(Integer, nullable=False, default=128)
    # When set, only students enrolled in this course may launch the lab.
    course_id: Mapped[int | None] = mapped_column(ForeignKey("courses.id", ondelete="SET NULL"), index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=ContentStatus.DRAFT.value, index=True)
    author_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    published_at = mapped_column(DateTime(timezone=True))
    deleted_at = mapped_column(DateTime(timezone=True))
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    author = relationship("User")
    course = relationship("Course")
    tasks = relationship("LabTask", order_by="LabTask.position", cascade="all, delete-orphan", lazy="selectin", back_populates="lab")


class LabTask(db.Model):
    __tablename__ = "lab_tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    lab_id: Mapped[int] = mapped_column(ForeignKey("labs.id", ondelete="CASCADE"), nullable=False, index=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    instructions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    hint: Mapped[str] = mapped_column(Text, nullable=False, default="")
    points: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    # Exactly one of these is set: a hashed fixed answer, or the name of a
    # per-session flag that the template places inside the container.
    answer_hash: Mapped[str | None] = mapped_column(String(255))
    token_key: Mapped[str | None] = mapped_column(String(40))

    lab = relationship("Lab", back_populates="tasks")


class LabSession(db.Model):
    __tablename__ = "lab_sessions"
    __table_args__ = (Index("ix_lab_sessions_user_lab", "user_id", "lab_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    public_id: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, default=lambda: uuid.uuid4().hex)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    lab_id: Mapped[int] = mapped_column(ForeignKey("labs.id", ondelete="CASCADE"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=LabSessionStatus.PROVISIONING, index=True)
    active_key: Mapped[str | None] = mapped_column(String(40), unique=True)
    started_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    expires_at = mapped_column(DateTime(timezone=True), nullable=False)
    last_activity_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    status_changed_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    ended_at = mapped_column(DateTime(timezone=True))
    end_reason: Mapped[str | None] = mapped_column(String(40))
    reset_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # Result snapshot, written when the session ends.
    score_percent: Mapped[int | None] = mapped_column(Integer)
    tasks_completed: Mapped[int | None] = mapped_column(Integer)
    tasks_total: Mapped[int | None] = mapped_column(Integer)

    lab = relationship("Lab")
    user = relationship("User")
    machines = relationship("LabMachine", order_by="LabMachine.id", cascade="all, delete-orphan")
    events = relationship("LabSessionEvent", order_by="LabSessionEvent.id", cascade="all, delete-orphan")


class LabMachine(db.Model):
    __tablename__ = "lab_machines"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("lab_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(40), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # workstation | server
    container_id: Mapped[str] = mapped_column(String(64), nullable=False)
    ip_address: Mapped[str | None] = mapped_column(String(45))
    subnet: Mapped[str | None] = mapped_column(String(50))
    has_terminal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class LabTaskAttempt(db.Model):
    __tablename__ = "lab_task_attempts"
    __table_args__ = (Index("ix_lab_task_attempts_session_task", "session_id", "task_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("lab_sessions.id", ondelete="CASCADE"), nullable=False)
    task_id: Mapped[int] = mapped_column(ForeignKey("lab_tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class LabSessionEvent(db.Model):
    __tablename__ = "lab_session_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("lab_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    event: Mapped[str] = mapped_column(String(40), nullable=False)
    detail: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class LabTerminalTicket(db.Model):
    __tablename__ = "lab_terminal_tickets"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("lab_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    token_version: Mapped[int] = mapped_column(Integer, nullable=False)
    expires_at = mapped_column(DateTime(timezone=True), nullable=False)
    used_at = mapped_column(DateTime(timezone=True))
