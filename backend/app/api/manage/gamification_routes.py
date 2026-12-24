"""
FILE: app/api/manage/gamification_routes.py

PURPOSE:
    Staff side of Phase 8:
      /manage/achievements    admin only: create, change, switch off, delete unused
      /manage/certificates    admin only: search, revoke, restore
      /manage/announcements   admin, or an instructor for their own courses
"""
from flask import Blueprint, request
from flask_jwt_extended import current_user

from app.extensions import limiter
from app.schemas.gamification import AchievementSchema, AnnouncementSchema, CertificateQuerySchema, RevokeSchema
from app.security.decorators import roles_required
from app.services import achievement_service, announcement_service, certificate_service
from app.utils.responses import success

manage_gamification_bp = Blueprint("manage_gamification", __name__, url_prefix="/manage")
STAFF = ("instructor", "admin")


def _body(schema, partial=False):
    return schema.load(request.get_json(silent=True) or {}, partial=partial)


# --------------------------------------------------------------------------- achievements
@manage_gamification_bp.get("/achievements")
@roles_required("admin")
def list_achievements():
    return success(achievement_service.list_admin())


@manage_gamification_bp.post("/achievements")
@roles_required("admin")
def create_achievement():
    return success({"achievement": achievement_service.create(current_user, _body(AchievementSchema()))}, "Achievement created.", 201)


@manage_gamification_bp.patch("/achievements/<int:achievement_id>")
@roles_required("admin")
def update_achievement(achievement_id):
    row = achievement_service.update(current_user, achievement_id, _body(AchievementSchema(), partial=True))
    return success({"achievement": row}, "Achievement saved.")


@manage_gamification_bp.delete("/achievements/<int:achievement_id>")
@roles_required("admin")
def delete_achievement(achievement_id):
    achievement_service.delete(current_user, achievement_id)
    return success(None, "Achievement deleted.")


# --------------------------------------------------------------------------- certificates
@manage_gamification_bp.get("/certificates")
@roles_required("admin")
def list_certificates():
    return success(certificate_service.list_admin(**CertificateQuerySchema().load(request.args)))


@manage_gamification_bp.post("/certificates/<int:certificate_id>/revoke")
@roles_required("admin")
def revoke_certificate(certificate_id):
    reason = _body(RevokeSchema())["reason"]
    return success({"certificate": certificate_service.set_revoked(current_user, certificate_id, True, reason)}, "Certificate revoked.")


@manage_gamification_bp.post("/certificates/<int:certificate_id>/restore")
@roles_required("admin")
def restore_certificate(certificate_id):
    return success({"certificate": certificate_service.set_revoked(current_user, certificate_id, False)}, "Certificate restored.")


# --------------------------------------------------------------------------- announcements
@manage_gamification_bp.get("/announcements")
@roles_required(*STAFF)
def list_announcements():
    return success(announcement_service.list_managed(current_user))


@manage_gamification_bp.post("/announcements")
@roles_required(*STAFF)
@limiter.limit("30 per minute")
def create_announcement():
    return success({"announcement": announcement_service.create(current_user, _body(AnnouncementSchema()))}, "Draft saved.", 201)


@manage_gamification_bp.patch("/announcements/<int:announcement_id>")
@roles_required(*STAFF)
def update_announcement(announcement_id):
    row = announcement_service.update(current_user, announcement_id, _body(AnnouncementSchema(), partial=True))
    return success({"announcement": row}, "Announcement saved.")


@manage_gamification_bp.post("/announcements/<int:announcement_id>/publish")
@roles_required(*STAFF)
@limiter.limit("10 per minute")
def publish_announcement(announcement_id):
    row, sent = announcement_service.publish(current_user, announcement_id)
    return success({"announcement": row, "notified": sent}, f"Published. {sent} notification(s) sent.")


@manage_gamification_bp.post("/announcements/<int:announcement_id>/withdraw")
@roles_required(*STAFF)
def withdraw_announcement(announcement_id):
    return success({"announcement": announcement_service.withdraw(current_user, announcement_id)}, "Announcement withdrawn.")


@manage_gamification_bp.delete("/announcements/<int:announcement_id>")
@roles_required(*STAFF)
def delete_announcement(announcement_id):
    announcement_service.delete(current_user, announcement_id)
    return success(None, "Draft deleted.")
