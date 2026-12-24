"""
FILE: app/services/notification_service.py

PURPOSE:
    The in-app notification subsystem (spec Part 13):
      * notify()            other services call this when something happens
      * list/count/mark     what the bell and the notifications page use
      * preferences         which categories a user wants to receive

FLOW:
    learning_service.enroll() ──> notify(user_id, ENROLLMENT, ...)  (no commit)
                              └─> db.session.commit()   one transaction for
                                                        the event and its message
    The frontend polls GET /me/notifications/unread-count (no websockets).

KEY CONCEPTS:
    * notify() never commits: the caller's commit stores the event and the
      notification together, so there is never a message about something
      that was rolled back.
    * Preferences are checked when the notification is created. A category
      that is switched off produces no row at all.
    * Account notifications (password changed …) are mandatory because they
      can reveal account takeover.

MODIFICATION NOTES:
    New category: add it to NotificationType.TYPES (label + default) and call
    notify() where the event happens. E-mail delivery would hook in here too
    (not implemented: do not claim it works until a mail provider is configured).
"""
from app.errors import ApiError
from app.extensions import db
from app.models import Notification, NotificationType, Profile, Role, User, user_roles
from app.utils.time import utcnow

MAX_PAGE = 50


def _profile(user_id: int) -> Profile:
    profile = db.session.get(Profile, user_id)
    if profile is None:
        profile = Profile(user_id=user_id, skills=[], notification_prefs={})
        db.session.add(profile)
        db.session.flush()
    return profile


def effective_prefs(profile: Profile | None) -> dict[str, bool]:
    stored = (profile.notification_prefs if profile else None) or {}
    prefs = {}
    for key, (_label, default) in NotificationType.TYPES.items():
        prefs[key] = True if key in NotificationType.MANDATORY else bool(stored.get(key, default))
    return prefs


def notify(user_id: int, type_: str, title: str, body: str | None = None, link: str | None = None) -> Notification | None:
    """Queue a notification in the current transaction (caller commits). Returns None if the user opted out."""
    if type_ not in NotificationType.TYPES:
        raise ValueError(f"Unknown notification type {type_!r}")
    if not effective_prefs(db.session.get(Profile, user_id))[type_]:
        return None
    notification = Notification(user_id=user_id, type=type_, title=title[:160], body=body, link=link)
    db.session.add(notification)
    return notification


def notify_many(user_ids, type_: str, title: str, body: str | None = None, link: str | None = None, exclude_id: int | None = None) -> int:
    """Same as notify() for a query of user ids, with one query for all preferences. Returns how many were created."""
    ids = set(db.session.execute(user_ids).scalars()) - {exclude_id}
    subquery = user_ids.with_only_columns(User.id)
    profiles = {p.user_id: p for p in db.session.execute(db.select(Profile).where(Profile.user_id.in_(subquery))).scalars()}
    rows = [Notification(user_id=i, type=type_, title=title[:160], body=body, link=link)
            for i in sorted(ids) if effective_prefs(profiles.get(i))[type_]]
    db.session.add_all(rows)
    return len(rows)


def notify_admins(type_: str, title: str, body: str | None = None, link: str | None = None, exclude_id: int | None = None) -> None:
    admin_ids = db.session.execute(
        db.select(User.id)
        .join(user_roles, user_roles.c.user_id == User.id)
        .join(Role, Role.id == user_roles.c.role_id)
        .where(Role.name == "admin", User.is_active.is_(True), User.deleted_at.is_(None))
    ).scalars().all()
    for admin_id in admin_ids:
        if admin_id != exclude_id:
            notify(admin_id, type_, title, body, link)


# --------------------------------------------------------------------------- reading
def unread_count(user) -> int:
    return db.session.execute(
        db.select(db.func.count(Notification.id)).where(Notification.user_id == user.id, Notification.is_read.is_(False))
    ).scalar_one()


def list_notifications(user, unread_only: bool = False, page: int = 1, per_page: int = 20) -> dict:
    per_page = max(1, min(per_page, MAX_PAGE))
    query = db.select(Notification).where(Notification.user_id == user.id)
    if unread_only:
        query = query.where(Notification.is_read.is_(False))
    total = db.session.execute(db.select(db.func.count()).select_from(query.subquery())).scalar_one()
    rows = db.session.execute(
        query.order_by(Notification.created_at.desc(), Notification.id.desc()).offset((page - 1) * per_page).limit(per_page)
    ).scalars().all()
    return {
        "items": [n.to_dict() for n in rows],
        "unread_count": unread_count(user),
        "pagination": {"page": page, "per_page": per_page, "total": total, "pages": max(1, -(-total // per_page))},
    }


def recent(user, limit: int = 5) -> list[dict]:
    rows = db.session.execute(
        db.select(Notification).where(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc(), Notification.id.desc()).limit(limit)
    ).scalars().all()
    return [n.to_dict() for n in rows]


def _own(user, notification_id: int) -> Notification:
    notification = db.session.get(Notification, notification_id)
    # 404 for other users' notifications: do not reveal that the id exists.
    if notification is None or notification.user_id != user.id:
        raise ApiError(404, "not_found", "Notification not found.")
    return notification


def mark_read(user, notification_id: int, read: bool = True) -> dict:
    notification = _own(user, notification_id)
    notification.is_read = read
    notification.read_at = utcnow() if read else None
    db.session.commit()
    return notification.to_dict()


def mark_all_read(user) -> int:
    rows = db.session.execute(
        db.select(Notification).where(Notification.user_id == user.id, Notification.is_read.is_(False))
    ).scalars().all()
    now = utcnow()
    for n in rows:
        n.is_read, n.read_at = True, now
    db.session.commit()
    return len(rows)


def delete(user, notification_id: int) -> None:
    db.session.delete(_own(user, notification_id))
    db.session.commit()


# --------------------------------------------------------------------------- preferences
def get_preferences(user) -> list[dict]:
    prefs = effective_prefs(db.session.get(Profile, user.id))
    return [
        {"type": key, "label": label, "enabled": prefs[key], "mandatory": key in NotificationType.MANDATORY}
        for key, (label, _default) in NotificationType.TYPES.items()
    ]


def set_preferences(user, changes: dict[str, bool]) -> list[dict]:
    unknown = sorted(set(changes) - set(NotificationType.TYPES))
    if unknown:
        raise ApiError(422, "validation_error", "Validation failed.", {k: ["Unknown notification type."] for k in unknown})
    blocked = sorted(k for k, v in changes.items() if k in NotificationType.MANDATORY and not v)
    if blocked:
        raise ApiError(422, "validation_error", "Validation failed.", {k: ["Security notifications cannot be turned off."] for k in blocked})
    profile = _profile(user.id)
    merged = dict(profile.notification_prefs or {})
    merged.update({k: bool(v) for k, v in changes.items()})
    profile.notification_prefs = merged  # reassign so SQLAlchemy sees the JSON change
    db.session.commit()
    return get_preferences(user)
