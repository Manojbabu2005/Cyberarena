"""
FILE: app/services/token_service.py

PURPOSE:
    Issues access tokens, and issues / rotates / revokes refresh tokens.
    Also sets and clears the refresh + CSRF cookies on responses.

THE TWO-TOKEN MODEL (read docs/AUTHENTICATION_AND_RBAC.md for diagrams):
    * Access token  — JWT, 15 minutes, sent as "Authorization: Bearer ...".
      The SPA keeps it only in memory (a JS variable), never in localStorage.
    * Refresh token — 256-bit random string in an HttpOnly cookie that
      JavaScript cannot read, limited to path /api/v1/auth. The database
      stores only its SHA-256 hash.

ROTATION + REUSE DETECTION:
    Every /auth/refresh call revokes the presented token ("rotated") and
    returns a brand-new one in the same *family*. If a token that was
    already rotated is presented again, someone may have stolen it, so the
    entire family (that login session) is revoked. A short grace window
    tolerates two browser tabs refreshing at the same instant.

CSRF:
    Cookies are sent automatically by the browser, which is what CSRF abuses.
    Defences: SameSite=Strict on the cookie, *and* double-submit — a second,
    JS-readable ``ca_csrf`` cookie whose value must be echoed in the
    ``X-CSRF-Token`` header. A malicious site cannot read our cookies, so it
    cannot produce the header.

USED BY:
    services/auth_service.py, api/auth/routes.py.
"""
import uuid
from datetime import timedelta

from flask import current_app, request
from flask_jwt_extended import create_access_token

from app.errors import ApiError
from app.extensions import db
from app.models import RefreshToken, User
from app.security.crypto import constant_time_equals, generate_token, hash_token
from app.services import audit_service
from app.utils.time import as_utc, utcnow


# --------------------------------------------------------------------------- access tokens
def issue_access_token(user: User) -> str:
    return create_access_token(
        identity=str(user.id),
        additional_claims={"tv": user.token_version, "roles": user.role_names},
    )


# --------------------------------------------------------------------------- refresh tokens
def _client_meta() -> dict:
    return {
        "user_agent": (request.headers.get("User-Agent") or "")[:255] or None,
        "ip_address": (request.remote_addr or "")[:45] or None,
    }


def issue_refresh_token(user: User, *, remember: bool, family_id: str | None = None, expires_at=None):
    """Create a refresh token row; returns (raw_token, record). Caller commits."""
    cfg = current_app.config
    ttl = cfg["REFRESH_TOKEN_TTL_REMEMBER"] if remember else cfg["REFRESH_TOKEN_TTL_SESSION"]
    raw = generate_token()
    record = RefreshToken(
        user_id=user.id,
        family_id=family_id or str(uuid.uuid4()),
        token_hash=hash_token(raw),
        remember=remember,
        # Rotation keeps the family's original expiry => absolute session lifetime.
        expires_at=expires_at or (utcnow() + ttl),
        **_client_meta(),
    )
    db.session.add(record)
    db.session.flush()
    return raw, record


def revoke_family(family_id: str, reason: str) -> None:
    now = utcnow()
    db.session.execute(
        db.update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now, revoked_reason=reason)
    )


def revoke_all_for_user(user_id: int, reason: str) -> None:
    now = utcnow()
    db.session.execute(
        db.update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now, revoked_reason=reason)
    )


def find_by_raw(raw: str | None, lock: bool = False) -> RefreshToken | None:
    """``lock=True`` holds the row until commit, so parallel requests queue up."""
    if not raw:
        return None
    query = db.select(RefreshToken).filter_by(token_hash=hash_token(raw))
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    return db.session.execute(query).scalar_one_or_none()


def rotate_refresh_token(raw: str | None):
    """Validate a presented refresh token and rotate it.

    Returns (user, new_raw_token, new_record). Raises ApiError(401) otherwise.
    """
    # Locked: otherwise simultaneous requests could each turn one token into a new session.
    record = find_by_raw(raw, lock=True)
    if record is None:
        raise ApiError(401, "invalid_refresh_token", "Session is invalid. Please log in again.")

    now = utcnow()
    if record.revoked_at is not None:
        grace = timedelta(seconds=current_app.config["REFRESH_REUSE_GRACE_SECONDS"])
        if record.revoked_reason == "rotated" and now - as_utc(record.revoked_at) <= grace:
            # Another tab rotated this token a moment ago; the browser already holds the new cookie.
            raise ApiError(401, "refresh_race", "Session was just refreshed; retry.")
        if record.revoked_reason == "rotated":
            revoke_family(record.family_id, "reuse_detected")
            audit_service.record(
                "auth.refresh_token_reuse",
                actor_id=record.user_id,
                target_type="user",
                target_id=record.user_id,
                details={"family_id": record.family_id},
            )
            db.session.commit()
        raise ApiError(401, "invalid_refresh_token", "Session is invalid. Please log in again.")

    if as_utc(record.expires_at) <= now:
        raise ApiError(401, "refresh_token_expired", "Session has expired. Please log in again.")

    user = db.session.get(User, record.user_id)
    if user is None or not user.is_active or user.deleted_at is not None:
        revoke_family(record.family_id, "account_inactive")
        db.session.commit()
        raise ApiError(401, "invalid_refresh_token", "Session is invalid. Please log in again.")

    new_raw, new_record = issue_refresh_token(
        user, remember=record.remember, family_id=record.family_id, expires_at=record.expires_at
    )
    record.revoked_at = now
    record.revoked_reason = "rotated"
    record.replaced_by_id = new_record.id
    db.session.commit()
    return user, new_raw, new_record


# --------------------------------------------------------------------------- cookies
def set_auth_cookies(response, raw_refresh: str, record: RefreshToken) -> None:
    cfg = current_app.config
    max_age = None
    if record.remember:
        max_age = int((as_utc(record.expires_at) - utcnow()).total_seconds())
    common = {"secure": cfg["COOKIE_SECURE"], "samesite": cfg["COOKIE_SAMESITE"], "max_age": max_age}
    response.set_cookie(
        cfg["REFRESH_COOKIE_NAME"], raw_refresh, httponly=True, path=cfg["REFRESH_COOKIE_PATH"], **common
    )
    response.set_cookie(cfg["CSRF_COOKIE_NAME"], generate_token(16), httponly=False, path="/", **common)


def clear_auth_cookies(response) -> None:
    cfg = current_app.config
    response.delete_cookie(cfg["REFRESH_COOKIE_NAME"], path=cfg["REFRESH_COOKIE_PATH"])
    response.delete_cookie(cfg["CSRF_COOKIE_NAME"], path="/")


def read_refresh_cookie() -> str | None:
    return request.cookies.get(current_app.config["REFRESH_COOKIE_NAME"])


def require_csrf() -> None:
    cfg = current_app.config
    cookie_value = request.cookies.get(cfg["CSRF_COOKIE_NAME"])
    header_value = request.headers.get(cfg["CSRF_HEADER_NAME"])
    if not constant_time_equals(cookie_value, header_value):
        raise ApiError(403, "csrf_failed", "CSRF validation failed.")
