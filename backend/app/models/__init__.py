"""
FILE: app/models/__init__.py

PURPOSE:
    Imports every model so SQLAlchemy's metadata (and therefore Alembic's
    autogenerate and ``db.create_all`` in tests) knows about every table.
    Add each new model module here.
"""
from app.models.audit_log import AuditLog
from app.models.tokens import EmailVerificationToken, PasswordResetToken, RefreshToken
from app.models.user import Profile, Role, RoleName, User, user_roles

__all__ = [
    "AuditLog",
    "EmailVerificationToken",
    "PasswordResetToken",
    "Profile",
    "RefreshToken",
    "Role",
    "RoleName",
    "User",
    "user_roles",
]
