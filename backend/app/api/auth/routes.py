"""
FILE: app/api/auth/routes.py

PURPOSE:
    HTTP layer for authentication. Every route: validate body with a schema
    -> call auth_service -> wrap the result in the standard envelope.

ENDPOINTS (all under /api/v1/auth — full reference in docs/API_DOCUMENTATION.md):
    POST   /register              create a Student account, send verification mail
    POST   /verify-email          consume an e-mail verification token
    POST   /resend-verification   send a new verification mail (generic reply)
    POST   /login                 -> access token in body, refresh + CSRF cookies
    POST   /refresh               rotate refresh cookie (needs X-CSRF-Token)
    POST   /logout                revoke this session, clear cookies (needs X-CSRF-Token)
    GET    /me                    current user (Bearer token)
    POST   /forgot-password       send reset mail (generic reply)
    POST   /reset-password        consume reset token, set new password
    POST   /change-password       logged-in password change (Bearer token)
    GET    /sessions              list my active sessions
    DELETE /sessions/<id>         revoke one of my sessions

RATE LIMITS:
    Applied per client IP with Flask-Limiter; exceeding them returns 429.
    Login also counts failures per e-mail address, so guessing one account's
    password from many addresses is slowed down too. The cost: somebody can
    block an account's login for up to 15 minutes, but never its open sessions.
"""
from flask import Blueprint, current_app, request
from flask_jwt_extended import current_user

from app.errors import ApiError
from app.extensions import db, limiter
from app.schemas.auth import (
    ChangePasswordSchema,
    EmailOnlySchema,
    LoginSchema,
    RegisterSchema,
    ResetPasswordSchema,
    TokenSchema,
)
from app.security.decorators import auth_required
from app.services import auth_service, token_service
from app.utils.responses import failure, success

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _json() -> dict:
    return request.get_json(silent=True) or {}


def _session_payload(user, access_token: str) -> dict:
    expires = current_app.config["JWT_ACCESS_TOKEN_EXPIRES"]
    return {
        "access_token": access_token,
        "token_type": "Bearer",
        "expires_in": int(expires.total_seconds()),
        "user": user.to_public_dict(),
    }


@auth_bp.after_request
def _no_store(response):
    # Auth responses carry tokens: never let browsers or proxies cache them.
    response.headers["Cache-Control"] = "no-store"
    return response


@auth_bp.post("/register")
@limiter.limit("5 per minute; 30 per hour")
def register():
    data = RegisterSchema().load(_json())
    user = auth_service.register(data["full_name"], data["email"], data["password"])
    message = (
        "Account created. Check your e-mail to verify your address."
        if not user.is_email_verified
        else "Account created. You can now log in."
    )
    return success({"user": user.to_public_dict()}, message, 201)


@auth_bp.post("/verify-email")
@limiter.limit("10 per minute")
def verify_email():
    data = TokenSchema().load(_json())
    user = auth_service.verify_email(data["token"])
    return success({"user": user.to_public_dict()}, "E-mail verified. You can now log in.")


@auth_bp.post("/resend-verification")
@limiter.limit("3 per minute; 10 per hour")
def resend_verification():
    data = EmailOnlySchema().load(_json())
    auth_service.resend_verification(data["email"])
    return success(None, auth_service.GENERIC_EMAIL_MESSAGE)


def _login_email() -> str:
    body = request.get_json(silent=True)
    email = body.get("email") if isinstance(body, dict) else None
    return "login:" + (auth_service.normalise_email(email)[:255] if isinstance(email, str) else "")


@auth_bp.post("/login")
@limiter.limit("10 per minute; 100 per hour")
@limiter.limit("10 per 15 minutes", key_func=_login_email, deduct_when=lambda response: response.status_code == 401)
def login():
    data = LoginSchema().load(_json())
    user, access, raw_refresh, record = auth_service.login(data["email"], data["password"], data["remember"])
    response, status = success(_session_payload(user, access), "Logged in.")
    token_service.set_auth_cookies(response, raw_refresh, record)
    return response, status


@auth_bp.post("/refresh")
@limiter.limit("30 per minute")
def refresh():
    token_service.require_csrf()
    try:
        user, raw_refresh, record = token_service.rotate_refresh_token(token_service.read_refresh_cookie())
    except ApiError as exc:
        response, status = failure(exc.message, exc.code, exc.status)
        if exc.code != "refresh_race":
            token_service.clear_auth_cookies(response)
        return response, status
    response, status = success(_session_payload(user, token_service.issue_access_token(user)), "Session refreshed.")
    token_service.set_auth_cookies(response, raw_refresh, record)
    return response, status


@auth_bp.post("/logout")
def logout():
    token_service.require_csrf()
    auth_service.logout(token_service.read_refresh_cookie())
    response, status = success(None, "Logged out.")
    token_service.clear_auth_cookies(response)
    return response, status


@auth_bp.get("/me")
@auth_required
def me():
    return success({"user": current_user.to_public_dict()})


@auth_bp.post("/forgot-password")
@limiter.limit("3 per minute; 10 per hour")
def forgot_password():
    data = EmailOnlySchema().load(_json())
    auth_service.forgot_password(data["email"])
    return success(None, auth_service.GENERIC_EMAIL_MESSAGE)


@auth_bp.post("/reset-password")
@limiter.limit("10 per minute")
def reset_password():
    data = ResetPasswordSchema().load(_json())
    auth_service.reset_password(data["token"], data["password"])
    response, status = success(None, "Password updated. Please log in with your new password.")
    token_service.clear_auth_cookies(response)
    return response, status


@auth_bp.post("/change-password")
@auth_required
@limiter.limit("5 per minute")
def change_password():
    data = ChangePasswordSchema().load(_json())
    current = token_service.find_by_raw(token_service.read_refresh_cookie())
    remember = bool(current and current.remember)
    user = current_user
    auth_service.change_password(user, data["current_password"], data["new_password"])
    # All sessions were revoked; give *this* device a fresh session so it stays logged in.
    raw_refresh, record = token_service.issue_refresh_token(user, remember=remember)
    db.session.commit()
    response, status = success(
        _session_payload(user, token_service.issue_access_token(user)),
        "Password changed. Other devices have been logged out.",
    )
    token_service.set_auth_cookies(response, raw_refresh, record)
    return response, status


@auth_bp.get("/sessions")
@auth_required
def list_sessions():
    return success({"sessions": auth_service.list_sessions(current_user, token_service.read_refresh_cookie())})


@auth_bp.delete("/sessions/<string:session_id>")
@auth_required
def revoke_session(session_id: str):
    auth_service.revoke_session(current_user, session_id)
    return success(None, "Session revoked.")
