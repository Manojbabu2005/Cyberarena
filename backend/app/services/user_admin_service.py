"""
FILE: app/services/user_admin_service.py

PURPOSE:
    Administrator operations on user accounts: search/list, view one user
    with recent history, replace roles, activate / deactivate.

ADMINISTRATIVE POLICY (enforced here, tested in tests/test_admin_users.py):
    * Only admins reach these functions (routes use @roles_required("admin")).
    * Every user keeps at least one role.
    * An admin cannot remove their own admin role or deactivate themselves
      (prevents accidental lock-out).
    * The last active admin can never be demoted or deactivated. Such changes
      lock the admin role row, so two admins removing each other at the same
      moment cannot leave the platform without one.
    * Role changes and deactivation bump ``token_version`` and revoke refresh
      tokens, so the change takes effect immediately, not after 15 minutes.
    * Every change is written to audit_logs.
"""
from sqlalchemy import func, or_
from sqlalchemy.orm import selectinload

from app.errors import ApiError
from app.extensions import db
from app.models import AuditLog, Role, RoleName, User, user_roles
from app.services import analytics_service, audit_service, token_service

VALID_ROLES = {r.value for r in RoleName}


def _get_user_or_404(user_id: int) -> User:
    user = db.session.get(User, user_id)
    if user is None or user.deleted_at is not None:
        raise ApiError(404, "not_found", "User not found.")
    return user


def _active_admin_count() -> int:
    return db.session.execute(
        db.select(func.count(User.id))
        .join(user_roles, user_roles.c.user_id == User.id)
        .join(Role, Role.id == user_roles.c.role_id)
        .where(Role.name == RoleName.ADMIN.value, User.is_active.is_(True), User.deleted_at.is_(None))
    ).scalar_one()


def _lock_admin_changes() -> None:
    db.session.execute(db.select(Role.id).where(Role.name == RoleName.ADMIN.value).with_for_update())


def list_users(*, search=None, role=None, status=None, page=1, per_page=20) -> dict:
    query = db.select(User).where(User.deleted_at.is_(None))
    if search:
        pattern = f"%{search.strip().lower()}%"
        query = query.where(or_(func.lower(User.email).like(pattern), func.lower(User.full_name).like(pattern)))
    if role:
        query = query.where(User.roles.any(Role.name == role))
    if status == "active":
        query = query.where(User.is_active.is_(True))
    elif status == "inactive":
        query = query.where(User.is_active.is_(False))

    total = db.session.execute(db.select(func.count()).select_from(query.subquery())).scalar_one()
    users = db.session.execute(
        query.options(selectinload(User.roles), selectinload(User.profile)).order_by(User.created_at.desc(), User.id.desc()).offset((page - 1) * per_page).limit(per_page)
    ).scalars().all()
    return {
        "items": [u.to_public_dict() for u in users],
        "pagination": {"page": page, "per_page": per_page, "total": total, "pages": (total + per_page - 1) // per_page},
    }


def get_user_detail(user_id: int) -> dict:
    user = _get_user_or_404(user_id)
    history = db.session.execute(
        db.select(AuditLog)
        .where(or_(AuditLog.actor_id == user.id, (AuditLog.target_type == "user") & (AuditLog.target_id == str(user.id))))
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(25)
    ).scalars().all()
    return {"user": user.to_public_dict(), "history": [h.to_dict() for h in history]}


def set_roles(admin: User, user_id: int, role_names: list[str]) -> User:
    names = sorted(set(role_names))
    invalid = [n for n in names if n not in VALID_ROLES]
    if invalid or not names:
        raise ApiError(422, "validation_error", "Validation failed.", {"roles": ["Provide one or more valid roles."]})
    _lock_admin_changes()
    db.session.refresh(admin)
    if not admin.is_active or not admin.has_any_role(RoleName.ADMIN.value):
        raise ApiError(403, "forbidden", "You are no longer an administrator.")
    user = db.session.get(User, _get_user_or_404(user_id).id, populate_existing=True)
    before = user.role_names

    removing_admin = RoleName.ADMIN.value in before and RoleName.ADMIN.value not in names
    if removing_admin and user.id == admin.id:
        raise ApiError(400, "cannot_demote_self", "You cannot remove your own admin role.")
    if removing_admin and user.is_active and _active_admin_count() <= 1:
        raise ApiError(400, "last_admin", "The last active administrator cannot be demoted.")

    user.roles = [Role.get_or_create(n) for n in names]
    user.bump_token_version()
    token_service.revoke_all_for_user(user.id, "roles_changed")
    audit_service.record(
        "admin.roles_changed",
        actor_id=admin.id,
        target_type="user",
        target_id=user.id,
        details={"before": before, "after": user.role_names},
    )
    db.session.commit()
    return user


def set_active(admin: User, user_id: int, is_active: bool) -> User:
    _lock_admin_changes()
    db.session.refresh(admin)
    if not admin.is_active or not admin.has_any_role(RoleName.ADMIN.value):
        raise ApiError(403, "forbidden", "You are no longer an administrator.")
    user = db.session.get(User, _get_user_or_404(user_id).id, populate_existing=True)
    if not is_active:
        if user.id == admin.id:
            raise ApiError(400, "cannot_deactivate_self", "You cannot deactivate your own account.")
        if user.has_any_role(RoleName.ADMIN.value) and user.is_active and _active_admin_count() <= 1:
            raise ApiError(400, "last_admin", "The last active administrator cannot be deactivated.")
    if user.is_active == is_active:
        return user
    user.is_active = is_active
    if not is_active:
        user.bump_token_version()
        token_service.revoke_all_for_user(user.id, "account_deactivated")
    audit_service.record(
        "admin.user_activated" if is_active else "admin.user_deactivated",
        actor_id=admin.id,
        target_type="user",
        target_id=user.id,
    )
    db.session.commit()
    return user


def list_audit_logs(*, action=None, page=1, per_page=50) -> dict:
    query = db.select(AuditLog)
    if action:
        query = query.where(AuditLog.action == action)
    total = db.session.execute(db.select(func.count()).select_from(query.subquery())).scalar_one()
    rows = db.session.execute(
        query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).offset((page - 1) * per_page).limit(per_page)
    ).scalars().all()
    return {
        "items": analytics_service.audit_rows(rows),
        "pagination": {"page": page, "per_page": per_page, "total": total, "pages": (total + per_page - 1) // per_page},
    }
