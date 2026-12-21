"""
FILE: app/security/jwt_callbacks.py

PURPOSE:
    Connects Flask-JWT-Extended to our User model and our error envelope.

EXECUTION FLOW (every request carrying "Authorization: Bearer <jwt>"):
    1. Flask-JWT-Extended verifies signature + expiry.
    2. ``check_if_token_revoked`` loads the user and rejects the token if the
       user is missing, deactivated, soft-deleted, or if the token's ``tv``
       (token_version) claim no longer matches — i.e. roles/password changed.
    3. ``user_lookup`` exposes that user as ``flask_jwt_extended.current_user``.
    4. Any failure is returned as a 401 JSON envelope by the loaders below.

USED BY:
    app/__init__.py calls ``register_jwt_callbacks(jwt)``.
"""
from flask import g
from flask_jwt_extended import JWTManager

from app.extensions import db
from app.models import User
from app.utils.responses import failure


def register_jwt_callbacks(jwt: JWTManager) -> None:
    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(_jwt_header, jwt_payload) -> bool:
        try:
            user = db.session.get(User, int(jwt_payload["sub"]))
        except (KeyError, TypeError, ValueError):
            return True
        if user is None or not user.is_active or user.deleted_at is not None:
            return True
        if jwt_payload.get("tv") != user.token_version:
            return True
        g._ca_current_user = user
        return False

    @jwt.user_lookup_loader
    def user_lookup(_jwt_header, jwt_payload):
        return g.get("_ca_current_user") or db.session.get(User, int(jwt_payload["sub"]))

    @jwt.unauthorized_loader
    def missing_token(reason):
        return failure("Authentication required.", "authentication_required", 401)

    @jwt.invalid_token_loader
    def invalid_token(reason):
        return failure("Invalid access token.", "invalid_token", 401)

    @jwt.expired_token_loader
    def expired_token(_jwt_header, _jwt_payload):
        return failure("Access token has expired.", "token_expired", 401)

    @jwt.revoked_token_loader
    def revoked_token(_jwt_header, _jwt_payload):
        return failure("Access token is no longer valid.", "token_revoked", 401)

    @jwt.user_lookup_error_loader
    def user_lookup_error(_jwt_header, _jwt_payload):
        return failure("Access token is no longer valid.", "token_revoked", 401)
