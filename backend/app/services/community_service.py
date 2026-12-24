"""
FILE: app/services/community_service.py

PURPOSE:
    What signed-in users can see about another learner: the public profile
    page behind the leaderboard and the "Public profile" switch in Settings.

PRIVACY:
    * Private (the default), disabled and deleted accounts all answer 404, so
      nobody can find out that a private profile exists.
    * Never included: e-mail address, certificate codes, quiz scores, courses
      in progress.
    * Points and level are left out when the learner hid themselves from the
      leaderboard, otherwise this page would undo that choice.
"""
from app.errors import ApiError
from app.extensions import db
from app.models import Course, Enrollment, Profile, User
from app.services import achievement_service
from app.utils.time import iso


def public_profile(viewer, user_id: int) -> dict:
    user = db.session.get(User, user_id)
    profile = db.session.get(Profile, user_id) if user else None
    mine = viewer.id == user_id
    if user is None or user.deleted_at is not None or not user.is_active or not (mine or (profile is not None and profile.is_public)):
        raise ApiError(404, "not_found", "This profile does not exist or is private.")
    completed = db.session.execute(
        db.select(Course.slug, Course.title, Enrollment.completed_at).join(Course, Course.id == Enrollment.course_id)
        .where(Enrollment.user_id == user_id, Enrollment.completed_at.is_not(None), Course.deleted_at.is_(None), Course.status == "published")
        .order_by(Enrollment.completed_at.desc())).all()
    show_score = profile is None or profile.show_on_leaderboard
    return {
        "id": user.id, "name": user.full_name, "avatar_url": profile.avatar_url if profile else None,
        "bio": (profile.bio if profile else None) or "", "skills": list(profile.skills or []) if profile else [],
        "member_since": iso(user.created_at), "is_me": mine, "is_public": bool(profile and profile.is_public),
        "level": achievement_service.level_for(achievement_service.total_points(user_id)) if show_score else None,
        "achievements": achievement_service.earned(user_id),
        "completed_courses": [{"slug": s, "title": t, "completed_at": iso(at)} for s, t, at in completed],
    }
