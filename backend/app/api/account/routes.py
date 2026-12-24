"""
FILE: app/api/account/routes.py

PURPOSE:
    Endpoints about "me", for any signed-in user (Phase 4):

    GET    /me/dashboard?utc_offset_minutes=330   dashboard data (dashboard_service)
    GET    /me/profile                             profile + learning statistics
    PATCH  /me/profile                             name, bio, skills, privacy flags
    PUT    /me/profile/avatar                      multipart field "avatar" (PNG/JPEG/WebP ≤ 512 kB)
    DELETE /me/profile/avatar
    GET    /me/notifications?unread_only=&page=    notification history
    GET    /me/notifications/unread-count          polled by the header bell
    POST   /me/notifications/<id>/read             {"read": true|false}
    POST   /me/notifications/read-all
    DELETE /me/notifications/<id>
    GET    /me/notification-preferences
    PUT    /me/notification-preferences            {"preferences": {"quiz_result": false}}

    GET    /media/avatars/<name>                   public: <img> tags cannot send a token.
                                                   Names are random, 128-bit, unguessable.
    GET    /media/content/<name>                   lesson images and downloads, same rule (Phase 7)

SECURITY:
    Every /me route acts on current_user only; ids in the URL are checked to
    belong to that user (404 otherwise). Writes are rate-limited lightly.
"""
from flask import Blueprint, request, send_from_directory
from flask_jwt_extended import current_user

from app.errors import ApiError
from app.extensions import limiter
from app.schemas.account import (
    DashboardQuerySchema,
    NotificationPreferencesSchema,
    NotificationQuerySchema,
    NotificationReadSchema,
    ProfileUpdateSchema,
)
from app.security.decorators import auth_required
from app.services import dashboard_service, file_service, notification_service, profile_service
from app.utils.responses import success

account_bp = Blueprint("account", __name__, url_prefix="/me")
media_bp = Blueprint("media", __name__, url_prefix="/media")

_MIME = {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp"}


@account_bp.get("/dashboard")
@auth_required
def dashboard():
    params = DashboardQuerySchema().load(request.args)
    return success({"dashboard": dashboard_service.dashboard(current_user, params["utc_offset_minutes"])})


@account_bp.get("/profile")
@auth_required
def get_profile():
    return success({"profile": profile_service.profile_dict(current_user)})


@account_bp.patch("/profile")
@auth_required
@limiter.limit("30 per minute")
def update_profile():
    data = ProfileUpdateSchema().load(request.get_json(silent=True) or {})
    return success({"profile": profile_service.update_profile(current_user, data)}, "Profile updated.")


@account_bp.put("/profile/avatar")
@auth_required
@limiter.limit("10 per minute")
def upload_avatar():
    return success({"profile": profile_service.set_avatar(current_user, request.files.get("avatar"))}, "Profile picture updated.")


@account_bp.delete("/profile/avatar")
@auth_required
def delete_avatar():
    return success({"profile": profile_service.remove_avatar(current_user)}, "Profile picture removed.")


@account_bp.get("/notifications")
@auth_required
def notifications():
    params = NotificationQuerySchema().load(request.args)
    return success(notification_service.list_notifications(current_user, **params))


@account_bp.get("/notifications/unread-count")
@auth_required
def unread_count():
    return success({"unread_count": notification_service.unread_count(current_user)})


@account_bp.post("/notifications/<int:notification_id>/read")
@auth_required
def mark_read(notification_id):
    data = NotificationReadSchema().load(request.get_json(silent=True) or {})
    return success({"notification": notification_service.mark_read(current_user, notification_id, data["read"])})


@account_bp.post("/notifications/read-all")
@auth_required
def mark_all_read():
    count = notification_service.mark_all_read(current_user)
    return success({"updated": count}, f"{count} notification(s) marked as read.")


@account_bp.delete("/notifications/<int:notification_id>")
@auth_required
def delete_notification(notification_id):
    notification_service.delete(current_user, notification_id)
    return success(None, "Notification deleted.")


@account_bp.get("/notification-preferences")
@auth_required
def get_preferences():
    return success({"preferences": notification_service.get_preferences(current_user)})


@account_bp.put("/notification-preferences")
@auth_required
def set_preferences():
    data = NotificationPreferencesSchema().load(request.get_json(silent=True) or {})
    return success({"preferences": notification_service.set_preferences(current_user, data["preferences"])},
                   "Notification preferences saved.")


@media_bp.get("/avatars/<string:name>")
def avatar(name):
    found = profile_service.avatar_path(name)
    if found is None:
        raise ApiError(404, "not_found", "Not found.")
    directory, filename = found
    response = send_from_directory(directory, filename, mimetype=_MIME[filename.rsplit(".", 1)[1]], max_age=86400)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = "default-src 'none'"
    return response


@media_bp.get("/content/<string:name>")
def content_file(name):
    found = file_service.locate(name)
    if found is None:
        raise ApiError(404, "not_found", "Not found.")
    directory, filename, mimetype, inline = found
    response = send_from_directory(directory, filename, mimetype=mimetype, as_attachment=not inline, max_age=86400)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = "default-src 'none'; sandbox"
    return response
