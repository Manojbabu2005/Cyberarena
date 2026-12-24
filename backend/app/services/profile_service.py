"""
FILE: app/services/profile_service.py

PURPOSE:
    "My Profile" (spec page 19) and the privacy part of Settings (page 20):
    name, biography, skills, profile picture, privacy flags, and a summary of
    learning statistics and completed courses.

AVATAR UPLOADS (security):
    * Only PNG, JPEG and WebP, recognised by their first bytes ("magic
      numbers"), never by the file name or the browser's Content-Type, which
      an attacker controls. SVG is refused: it can contain scripts.
    * At most AVATAR_MAX_BYTES (512 kB); Flask also rejects requests over
      MAX_CONTENT_LENGTH before they reach us.
    * Saved under UPLOAD_FOLDER/avatars with a random name, so the original
      file name (which could contain "../") is never used, and names cannot
      be guessed. The old file is deleted when replaced.
    * Served by api/account/routes.py with the correct Content-Type and
      X-Content-Type-Options: nosniff.

CONNECTIONS:
    api/account/routes.py, dashboard_service.learning_stats, models Profile.
"""
import os
import re
import secrets

from flask import current_app

from app.errors import ApiError
from app.extensions import db
from app.models import Profile
from app.services import achievement_service, audit_service
from app.services.dashboard_service import learning_stats
from app.services.learning_service import my_enrollments
from app.utils.time import iso

AVATAR_URL_PREFIX = "/api/v1/media/avatars/"
AVATAR_NAME = re.compile(r"^[0-9a-f]{32}\.(png|jpg|webp)$")
_SIGNATURES = (
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"\xff\xd8\xff", "jpg"),
)


def get_profile_row(user) -> Profile:
    profile = db.session.get(Profile, user.id)
    if profile is None:
        profile = Profile(user_id=user.id, skills=[], notification_prefs={})
        db.session.add(profile)
        db.session.flush()
    return profile


def profile_dict(user) -> dict:
    profile = get_profile_row(user)
    courses = my_enrollments(user)
    completed = [
        {"slug": c["slug"], "title": c["title"], "completed_at": c["enrollment"]["completed_at"]}
        for c in courses if c["enrollment"]["completed"]
    ]
    return {
        "user": user.to_public_dict(),
        "bio": profile.bio or "",
        "skills": list(profile.skills or []),
        "avatar_url": profile.avatar_url,
        "is_public": profile.is_public,
        "show_on_leaderboard": profile.show_on_leaderboard,
        "member_since": iso(user.created_at),
        "stats": learning_stats(user, courses),
        "completed_courses": completed,
        "achievements": achievement_service.earned(user.id),
        "level": achievement_service.level_for(achievement_service.total_points(user.id)),
    }


def _clean_skills(skills: list[str]) -> list[str]:
    seen, result = set(), []
    for skill in skills:
        text = " ".join(skill.split())
        if text and text.lower() not in seen:
            seen.add(text.lower())
            result.append(text)
    return result


def update_profile(user, data: dict) -> dict:
    profile = get_profile_row(user)
    changed = sorted(data)
    if "full_name" in data:
        user.full_name = " ".join(data["full_name"].split())
    if "bio" in data:
        profile.bio = data["bio"].strip() or None
    if "skills" in data:
        profile.skills = _clean_skills(data["skills"])
    for flag in ("is_public", "show_on_leaderboard"):
        if flag in data:
            setattr(profile, flag, data[flag])
    audit_service.record("profile.updated", actor_id=user.id, target_type="user", target_id=user.id,
                         details={"fields": changed})
    db.session.commit()
    return profile_dict(user)


# --------------------------------------------------------------------------- avatar
def _avatar_dir() -> str:
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], "avatars")
    os.makedirs(path, exist_ok=True)
    return path


def detect_image_type(head: bytes) -> str | None:
    for signature, ext in _SIGNATURES:
        if head.startswith(signature):
            return ext
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    return None


def _delete_avatar_file(url: str | None) -> None:
    if not url or not url.startswith(AVATAR_URL_PREFIX):
        return
    name = url[len(AVATAR_URL_PREFIX):]
    if AVATAR_NAME.match(name):
        try:
            os.remove(os.path.join(_avatar_dir(), name))
        except FileNotFoundError:
            pass


def set_avatar(user, file_storage) -> dict:
    if file_storage is None:
        raise ApiError(422, "validation_error", "Validation failed.", {"avatar": ["Choose an image file."]})
    limit = current_app.config["AVATAR_MAX_BYTES"]
    data = file_storage.stream.read(limit + 1)
    if len(data) > limit:
        raise ApiError(413, "file_too_large", f"Images must be {limit // 1024} kB or smaller.")
    ext = detect_image_type(data[:16])
    if ext is None:
        raise ApiError(422, "validation_error", "Validation failed.", {"avatar": ["Upload a PNG, JPEG or WebP image."]})
    name = f"{secrets.token_hex(16)}.{ext}"
    with open(os.path.join(_avatar_dir(), name), "wb") as fh:
        fh.write(data)
    profile = get_profile_row(user)
    old = profile.avatar_url
    profile.avatar_url = AVATAR_URL_PREFIX + name
    audit_service.record("profile.avatar_changed", actor_id=user.id, target_type="user", target_id=user.id)
    db.session.commit()
    _delete_avatar_file(old)
    return profile_dict(user)


def remove_avatar(user) -> dict:
    profile = get_profile_row(user)
    old = profile.avatar_url
    profile.avatar_url = None
    db.session.commit()
    _delete_avatar_file(old)
    return profile_dict(user)


def avatar_path(name: str) -> tuple[str, str] | None:
    """(directory, filename) for a stored avatar, or None if the name is not one we generate."""
    if not AVATAR_NAME.match(name):
        return None
    return _avatar_dir(), name
