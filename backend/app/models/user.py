"""
FILE: app/models/user.py

PURPOSE:
    SQLAlchemy models for accounts and authorisation:
      * ``Role``        -> table ``roles``       (student / instructor / admin)
      * ``user_roles``  -> association table     (many-to-many users <-> roles)
      * ``User``        -> table ``users``
      * ``Profile``     -> table ``profiles``    (one-to-one with users)

WHY IT EXISTS:
    The specification asks for normalised ``roles`` + ``user_roles`` tables
    instead of a single role column, so a user can hold several roles and new
    roles can be added without a schema change.

USED BY:
    services/auth_service.py, services/user_admin_service.py,
    security/jwt_callbacks.py, security/decorators.py, cli.py, tests.

IMPORTANT CONCEPTS:
    * ``password_hash`` stores a salted scrypt hash, never the password.
    * ``token_version`` is copied into every access token. Incrementing it
      (role change, deactivation, password change) invalidates all existing
      access tokens immediately — see security/jwt_callbacks.py.
    * ``deleted_at`` implements soft deletion (rows are kept for audit history).

BEFORE MODIFYING:
    Any column change needs a new Alembic migration:
        flask --app run db migrate -m "describe change"  then review the file.
"""
import enum

from sqlalchemy import JSON, Boolean, Column, DateTime, ForeignKey, Integer, String, Table, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql.expression import false as sa_false, text, true as sa_true

from app.extensions import db
from app.utils.time import iso, utcnow


class RoleName(str, enum.Enum):
    """Supported platform roles. Public registration creates STUDENT only."""

    STUDENT = "student"
    INSTRUCTOR = "instructor"
    ADMIN = "admin"


ROLE_PRIORITY = [RoleName.ADMIN.value, RoleName.INSTRUCTOR.value, RoleName.STUDENT.value]


user_roles = Table(
    "user_roles",
    db.metadata,
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", Integer, ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    Column("assigned_at", DateTime(timezone=True), nullable=False, default=utcnow),
)


class Role(db.Model):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(String(255))
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    @classmethod
    def get_or_create(cls, name: str) -> "Role":
        role = db.session.execute(db.select(cls).filter_by(name=name)).scalar_one_or_none()
        if role is None:
            role = cls(name=name)
            db.session.add(role)
            db.session.flush()
        return role


class User(db.Model):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    email_verified_at = mapped_column(DateTime(timezone=True), nullable=True)
    token_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_login_at = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at = mapped_column(DateTime(timezone=True), nullable=True)
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    # Loaded when used. Lists of users add selectinload(), see user_admin_service.
    roles: Mapped[list[Role]] = relationship(secondary=user_roles)
    profile: Mapped["Profile"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )

    # --- helpers -----------------------------------------------------------
    @property
    def role_names(self) -> list[str]:
        names = {role.name for role in self.roles}
        return [name for name in ROLE_PRIORITY if name in names]

    @property
    def primary_role(self) -> str:
        """Highest-privilege role; decides which dashboard the SPA opens."""
        names = self.role_names
        return names[0] if names else RoleName.STUDENT.value

    def has_any_role(self, *names: str) -> bool:
        return bool(set(self.role_names) & set(names))

    @property
    def is_email_verified(self) -> bool:
        return self.email_verified_at is not None

    def bump_token_version(self) -> None:
        self.token_version = (self.token_version or 0) + 1

    def to_public_dict(self) -> dict:
        """Safe representation — never includes the password hash or token data."""
        return {
            "id": self.id,
            "email": self.email,
            "full_name": self.full_name,
            "roles": self.role_names,
            "primary_role": self.primary_role,
            "is_active": self.is_active,
            "email_verified": self.is_email_verified,
            "created_at": iso(self.created_at),
            "last_login_at": iso(self.last_login_at),
            "avatar_url": self.profile.avatar_url if self.profile else None,
        }


class Profile(db.Model):
    __tablename__ = "profiles"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    bio: Mapped[str | None] = mapped_column(Text)
    avatar_url: Mapped[str | None] = mapped_column(String(500))
    skills = mapped_column(JSON, nullable=False, default=list)
    # Privacy (Phase 4). Profiles are private by default (services/community_service.py);
    # the leaderboard hides users who opted out.
    is_public: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=sa_false())
    show_on_leaderboard: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=sa_true())
    # Last UTC offset the browser reported, so streak badges use the learner's own days.
    utc_offset_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    # {notification_type: bool}; missing keys fall back to NotificationType defaults.
    notification_prefs = mapped_column(JSON, nullable=False, default=dict, server_default=text("'{}'"))
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    user: Mapped[User] = relationship(back_populates="profile")
