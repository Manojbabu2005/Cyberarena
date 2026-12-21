"""
FILE: app/security/decorators.py

PURPOSE:
    Route decorators that enforce authentication and role-based access
    control (RBAC) on the *server*. The React app hides admin links from
    students, but that is only convenience — these decorators are the real
    security boundary (spec Part 2: "enforced in the Flask backend").

USAGE:
    @admin_bp.get("/users")
    @roles_required("admin")
    def list_users(): ...

HOW IT WORKS:
    ``verify_jwt_in_request()`` validates the Bearer token (and, via
    jwt_callbacks.py, its token_version). The user's roles are then read from
    the database (not trusted from the token), and a 403 is raised if none
    of the required roles is present.
"""
from functools import wraps

from flask_jwt_extended import current_user, verify_jwt_in_request

from app.errors import ApiError


def auth_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        return fn(*args, **kwargs)

    return wrapper


def roles_required(*role_names: str):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            if not current_user.has_any_role(*role_names):
                raise ApiError(403, "forbidden", "You do not have permission to perform this action.")
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def optional_user():
    """Return the logged-in user if a valid Bearer token was sent, else None.

    Used by public endpoints that show extra data (e.g. progress) to
    logged-in visitors. An *invalid or expired* token still returns 401, so
    the SPA refreshes it instead of silently seeing the anonymous view.
    """
    from flask_jwt_extended import get_jwt_identity

    verify_jwt_in_request(optional=True)
    return current_user if get_jwt_identity() else None
