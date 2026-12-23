"""
FILE: app/services/auth_service.py

PURPOSE:
    All account workflows: register, verify e-mail, login, logout, forgot /
    reset password, change password, list and revoke sessions.

WHY HERE AND NOT IN THE ROUTES:
    Routes only translate HTTP <-> Python. Keeping the rules here makes them
    testable and reusable (e.g. by CLI commands) and keeps each route ~5 lines.

SECURITY DECISIONS WORTH KNOWING FOR INTERVIEWS:
    * Registration always assigns the Student role — the request schema
      rejects any "role" field outright.
    * Login returns the same "Invalid email or password" for unknown e-mail
      and wrong password, and takes similar time (DUMMY_HASH), so attackers
      cannot enumerate accounts.
    * forgot-password / resend-verification always return the same generic
      success message for the same reason.
    * One-time tokens are hashed, time-limited and single use; issuing a new
      one invalidates older unused ones.
    * Password reset / change bumps ``token_version`` and revokes every
      refresh token, logging out all other devices.

USED BY:
    api/auth/routes.py, tests/test_auth_*.py.
"""
from flask import current_app
from sqlalchemy.exc import IntegrityError

from app.errors import ApiError
from app.extensions import db
from app.models import EmailVerificationToken, PasswordResetToken, Profile, RefreshToken, Role, RoleName, User
from app.security.crypto import generate_token, hash_token
from app.security.passwords import hash_password, password_policy_errors, verify_password
from app.models import NotificationType
from app.services import audit_service, mail_service, notification_service, token_service
from app.utils.time import iso, as_utc, utcnow

GENERIC_EMAIL_MESSAGE = "If an account exists for that e-mail, a message has been sent."


def normalise_email(email: str) -> str:
    return email.strip().lower()


def get_user_by_email(email: str) -> User | None:
    return db.session.execute(
        db.select(User).filter_by(email=normalise_email(email))
    ).scalar_one_or_none()


def _check_password_policy(password: str, email: str | None) -> None:
    problems = password_policy_errors(password, email)
    if problems:
        raise ApiError(422, "validation_error", "Validation failed.", {"password": problems})


# --------------------------------------------------------------------------- one-time tokens
def _issue_one_time_token(model, user: User, ttl) -> str:
    now = utcnow()
    # Invalidate older unused tokens of the same kind.
    db.session.execute(
        db.update(model).where(model.user_id == user.id, model.used_at.is_(None)).values(used_at=now)
    )
    raw = generate_token()
    db.session.add(model(user_id=user.id, token_hash=hash_token(raw), expires_at=now + ttl))
    return raw


def _consume_one_time_token(model, raw: str):
    # The row lock keeps the token single use when two requests arrive together.
    record = db.session.execute(
        db.select(model).filter_by(token_hash=hash_token(raw or "")).with_for_update()
    ).scalar_one_or_none()
    if record is None or record.used_at is not None or as_utc(record.expires_at) <= utcnow():
        raise ApiError(400, "invalid_or_expired_token", "This link is invalid or has expired.")
    record.used_at = utcnow()
    return record


# --------------------------------------------------------------------------- registration
def register(full_name: str, email: str, password: str) -> User:
    email = normalise_email(email)
    _check_password_policy(password, email)
    if get_user_by_email(email) is not None:
        raise ApiError(409, "email_taken", "An account with this e-mail already exists.")

    user = User(email=email, full_name=full_name.strip(), password_hash=hash_password(password))
    user.roles.append(Role.get_or_create(RoleName.STUDENT.value))
    user.profile = Profile(skills=[])
    if not current_app.config["REQUIRE_EMAIL_VERIFICATION"]:
        user.email_verified_at = utcnow()
    db.session.add(user)
    try:
        db.session.flush()
    except IntegrityError:  # the same address was registered a moment ago
        db.session.rollback()
        raise ApiError(409, "email_taken", "An account with this e-mail already exists.")

    raw = None
    if not user.is_email_verified:
        raw = _issue_one_time_token(EmailVerificationToken, user, current_app.config["EMAIL_VERIFICATION_TTL"])
    audit_service.record("auth.register", actor_id=user.id, target_type="user", target_id=user.id)
    db.session.commit()
    if raw:
        mail_service.send_verification_email(user.email, user.full_name, raw)
    return user


def verify_email(raw_token: str) -> User:
    record = _consume_one_time_token(EmailVerificationToken, raw_token)
    user = db.session.get(User, record.user_id)
    if user.email_verified_at is None:
        user.email_verified_at = utcnow()
        notification_service.notify(
            user.id, NotificationType.ACCOUNT, "Welcome to CyberArena",
            "Your e-mail address is verified. Browse the course catalogue to start learning.", "/app/student/courses",
        )
    audit_service.record("auth.email_verified", actor_id=user.id, target_type="user", target_id=user.id)
    db.session.commit()
    return user


def resend_verification(email: str) -> None:
    user = get_user_by_email(email)
    if user is None or user.is_email_verified or not user.is_active:
        return
    raw = _issue_one_time_token(EmailVerificationToken, user, current_app.config["EMAIL_VERIFICATION_TTL"])
    db.session.commit()
    mail_service.send_verification_email(user.email, user.full_name, raw)


# --------------------------------------------------------------------------- login / logout
def login(email: str, password: str, remember: bool):
    """Returns (user, access_token, raw_refresh, refresh_record)."""
    user = get_user_by_email(email)
    # Always run the hash check (DUMMY_HASH when the user is unknown) to equalise timing.
    password_ok = verify_password(user.password_hash if user else None, password)
    if user is None or user.deleted_at is not None or not password_ok:
        audit_service.record(
            "auth.login_failed",
            actor_id=user.id if user else None,
            details={"email": normalise_email(email)[:255]},
        )
        db.session.commit()
        raise ApiError(401, "invalid_credentials", "Invalid email or password.")
    if not user.is_active:
        raise ApiError(403, "account_inactive", "This account has been deactivated. Contact an administrator.")
    if current_app.config["REQUIRE_EMAIL_VERIFICATION"] and not user.is_email_verified:
        raise ApiError(403, "email_not_verified", "Please verify your e-mail address before logging in.")

    user.last_login_at = utcnow()
    raw_refresh, record = token_service.issue_refresh_token(user, remember=remember)
    audit_service.record("auth.login", actor_id=user.id, target_type="user", target_id=user.id)
    db.session.commit()
    return user, token_service.issue_access_token(user), raw_refresh, record


def logout(raw_refresh: str | None) -> None:
    record = token_service.find_by_raw(raw_refresh)
    if record is None:
        return
    token_service.revoke_family(record.family_id, "logout")
    audit_service.record("auth.logout", actor_id=record.user_id, target_type="user", target_id=record.user_id)
    db.session.commit()


# --------------------------------------------------------------------------- passwords
def forgot_password(email: str) -> None:
    user = get_user_by_email(email)
    if user is None or not user.is_active or user.deleted_at is not None:
        return
    raw = _issue_one_time_token(PasswordResetToken, user, current_app.config["PASSWORD_RESET_TTL"])
    audit_service.record("auth.password_reset_requested", actor_id=user.id, target_type="user", target_id=user.id)
    db.session.commit()
    mail_service.send_password_reset_email(user.email, user.full_name, raw)


def _set_new_password(user: User, new_password: str, reason: str) -> None:
    user.password_hash = hash_password(new_password)
    user.bump_token_version()
    token_service.revoke_all_for_user(user.id, reason)


def reset_password(raw_token: str, new_password: str) -> None:
    record = _consume_one_time_token(PasswordResetToken, raw_token)
    user = db.session.get(User, record.user_id)
    _check_password_policy(new_password, user.email)
    _set_new_password(user, new_password, "password_reset")
    # Proving control of the mailbox also proves the e-mail address.
    if user.email_verified_at is None:
        user.email_verified_at = utcnow()
    audit_service.record("auth.password_reset", actor_id=user.id, target_type="user", target_id=user.id)
    notification_service.notify(
        user.id, NotificationType.ACCOUNT, "Your password was reset",
        "All other sessions were signed out. If this was not you, contact an administrator.", "/app/student/settings",
    )
    db.session.commit()


def change_password(user: User, current_password: str, new_password: str) -> None:
    if not verify_password(user.password_hash, current_password):
        raise ApiError(400, "invalid_current_password", "Current password is incorrect.")
    _check_password_policy(new_password, user.email)
    _set_new_password(user, new_password, "password_changed")
    audit_service.record("auth.password_changed", actor_id=user.id, target_type="user", target_id=user.id)
    notification_service.notify(
        user.id, NotificationType.ACCOUNT, "Your password was changed",
        "If this was not you, reset your password immediately.", "/app/student/settings",
    )
    db.session.commit()


# --------------------------------------------------------------------------- sessions
def list_sessions(user: User, current_raw_refresh: str | None) -> list[dict]:
    current = token_service.find_by_raw(current_raw_refresh)
    now = utcnow()
    rows = db.session.execute(
        db.select(RefreshToken)
        .filter_by(user_id=user.id)
        .where(RefreshToken.revoked_at.is_(None))
        .order_by(RefreshToken.created_at.desc())
    ).scalars()
    sessions = []
    for row in rows:
        if as_utc(row.expires_at) <= now:
            continue
        sessions.append(
            {
                "id": row.family_id,
                "user_agent": row.user_agent,
                "ip_address": row.ip_address,
                "last_active_at": iso(row.created_at),
                "expires_at": iso(row.expires_at),
                "remember": row.remember,
                "current": current is not None and current.family_id == row.family_id,
            }
        )
    return sessions


def revoke_session(user: User, family_id: str) -> None:
    exists = db.session.execute(
        db.select(RefreshToken.id).filter_by(user_id=user.id, family_id=family_id).limit(1)
    ).scalar_one_or_none()
    if exists is None:
        # Same response for "not yours" and "does not exist": no cross-user probing.
        raise ApiError(404, "not_found", "Session not found.")
    token_service.revoke_family(family_id, "user_revoked")
    audit_service.record("auth.session_revoked", actor_id=user.id, target_type="session", target_id=family_id)
    db.session.commit()
