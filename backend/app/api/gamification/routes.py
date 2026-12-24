"""
FILE: app/api/gamification/routes.py

PURPOSE:
    Learner side of Phase 8:
      GET /me/achievements      badges, progress, level (also catches up missed awards)
      GET /me/certificates      own certificates
      GET /me/announcements     announcements meant for this user
      GET /me/analytics         own charts and tables
      GET /learners/<id>        another learner's public profile
      GET /certificates/<code>  public verification, no login

CONNECTIONS:
    achievement_service, certificate_service, announcement_service,
    community_service, student_analytics_service.
"""
from flask import Blueprint, request
from flask_jwt_extended import current_user

from app.extensions import db, limiter
from app.schemas.analytics import PeriodSchema
from app.security.decorators import auth_required
from app.services import achievement_service, announcement_service, certificate_service, community_service, student_analytics_service
from app.services.progress import lock_learner
from app.utils.responses import success

gamification_bp = Blueprint("gamification", __name__)


def _catch_up(user_id: int) -> None:
    """Courses finished before Phase 8, new badges, or an award that failed earlier."""
    lock_learner(user_id)
    certificate_service.issue_missing(user_id)
    db.session.commit()
    achievement_service.award(user_id)


@gamification_bp.get("/me/achievements")
@auth_required
def achievements():
    _catch_up(current_user.id)
    return success({"achievements": achievement_service.overview(current_user)})


@gamification_bp.get("/me/certificates")
@auth_required
def certificates():
    _catch_up(current_user.id)
    return success({"certificates": certificate_service.list_mine(current_user)})


@gamification_bp.get("/me/announcements")
@auth_required
def announcements():
    return success({"announcements": announcement_service.visible(current_user)})


@gamification_bp.get("/me/analytics")
@auth_required
def my_analytics():
    params = PeriodSchema().load(request.args)
    return success({"analytics": student_analytics_service.overview(current_user, params["days"], params["utc_offset_minutes"])})


@gamification_bp.get("/learners/<int:user_id>")
@auth_required
@limiter.limit("60 per minute")
def learner(user_id):
    return success({"learner": community_service.public_profile(current_user, user_id)})


@gamification_bp.get("/certificates/<string:code>")
@limiter.limit("30 per minute")
def verify_certificate(code):
    return success({"certificate": certificate_service.verify(code)})
