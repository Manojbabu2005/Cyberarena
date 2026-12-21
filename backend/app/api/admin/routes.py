"""
FILE: app/api/admin/routes.py

PURPOSE:
    Admin-only user management and audit-log endpoints (/api/v1/admin).

SECURITY:
    Every route carries @roles_required("admin"). A Student or Instructor
    token receives 403; no token receives 401. Business rules (last admin,
    no self-demotion, ...) live in services/user_admin_service.py.

ENDPOINTS:
    GET   /users                  ?search=&role=&status=&page=&per_page=
    GET   /users/<id>             user + recent account history
    PUT   /users/<id>/roles       {"roles": ["student", "instructor"]}
    PATCH /users/<id>/status      {"is_active": false}
    GET   /audit-logs             ?action=&page=&per_page=
"""
from flask import Blueprint, request
from flask_jwt_extended import current_user

from app.schemas.admin import AuditQuerySchema, SetRolesSchema, SetStatusSchema, UserListQuerySchema
from app.security.decorators import roles_required
from app.services import user_admin_service
from app.utils.responses import success

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.get("/users")
@roles_required("admin")
def list_users():
    params = UserListQuerySchema().load(request.args)
    return success(user_admin_service.list_users(**params))


@admin_bp.get("/users/<int:user_id>")
@roles_required("admin")
def get_user(user_id: int):
    return success(user_admin_service.get_user_detail(user_id))


@admin_bp.put("/users/<int:user_id>/roles")
@roles_required("admin")
def set_roles(user_id: int):
    data = SetRolesSchema().load(request.get_json(silent=True) or {})
    user = user_admin_service.set_roles(current_user, user_id, data["roles"])
    return success({"user": user.to_public_dict()}, "Roles updated.")


@admin_bp.patch("/users/<int:user_id>/status")
@roles_required("admin")
def set_status(user_id: int):
    data = SetStatusSchema().load(request.get_json(silent=True) or {})
    user = user_admin_service.set_active(current_user, user_id, data["is_active"])
    return success({"user": user.to_public_dict()}, "Account activated." if user.is_active else "Account deactivated.")


@admin_bp.get("/audit-logs")
@roles_required("admin")
def list_audit_logs():
    params = AuditQuerySchema().load(request.args)
    return success(user_admin_service.list_audit_logs(**params))
