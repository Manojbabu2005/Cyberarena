"""
FILE: app/services/ctf_authoring_service.py

PURPOSE:
    Challenge management for instructors and admins (Phase 5, page 29):
    create / edit / archive challenges, manage hints, set the flag, and the
    same review workflow as courses (draft -> pending_review -> published,
    with rejected / unpublished paths).

PERMISSIONS (enforced here, not only in the UI):
    * Instructors see and edit only challenges they authored (others -> 404,
      so drafts cannot be probed). They can edit only draft/rejected ones.
    * Admins manage every challenge, review, publish and unpublish.

FLAG HANDLING:
    * The flag is write-only: it is hashed on input (ctf_service.hash_flag)
      and responses only say ``has_flag``. Editing a challenge without a
      ``flag`` field keeps the existing hash.
    * Changing case sensitivity without a new flag is refused, because the
      stored hash was made from the old normalisation.

SCORING NOTE:
    Editing ``points`` affects future solves only; past awards are ledger
    rows and stay as they were (auditable history is never rewritten).

CONNECTIONS:
    models/ctf.py, api/manage/challenge_routes.py, ctf_service.py,
    notification_service.py, audit_service.py.
"""
from sqlalchemy import func

from app.errors import ApiError
from app.extensions import db
from app.models import (
    Challenge,
    ChallengeHint,
    ChallengeSubmission,
    ContentApproval,
    ContentStatus,
    NotificationType,
    User,
)
from app.models.user import RoleName
from app.services import audit_service, notification_service
from app.services.authoring_service import _unique_slug
from app.services.ctf_service import category_label, hash_flag
from app.utils.time import iso, utcnow

EDITABLE_BY_INSTRUCTOR = {ContentStatus.DRAFT.value, ContentStatus.REJECTED.value}
FIELDS = ("title", "summary", "description", "category", "difficulty", "points")


def _is_admin(user) -> bool:
    return user.has_any_role(RoleName.ADMIN.value)


def _get(challenge_id: int) -> Challenge:
    challenge = db.session.get(Challenge, challenge_id)
    if challenge is None or challenge.deleted_at is not None:
        raise ApiError(404, "not_found", "Challenge not found.")
    return challenge


def get_managed(user, challenge_id: int) -> Challenge:
    challenge = _get(challenge_id)
    if not _is_admin(user) and challenge.author_id != user.id:
        raise ApiError(404, "not_found", "Challenge not found.")
    return challenge


def get_editable(user, challenge_id: int) -> Challenge:
    challenge = get_managed(user, challenge_id)
    if not _is_admin(user) and challenge.status not in EDITABLE_BY_INSTRUCTOR:
        raise ApiError(409, "content_locked", "This challenge is submitted or published and can no longer be edited by instructors.")
    return challenge


# --------------------------------------------------------------------------- serialisers
def _stats(challenge_ids: list[int]) -> dict[int, dict]:
    if not challenge_ids:
        return {}
    rows = db.session.execute(
        db.select(
            ChallengeSubmission.challenge_id,
            func.count(),
            func.count(func.distinct(ChallengeSubmission.user_id)),
        )
        .where(ChallengeSubmission.challenge_id.in_(challenge_ids))
        .group_by(ChallengeSubmission.challenge_id)
    ).all()
    solves = dict(
        db.session.execute(
            db.select(ChallengeSubmission.challenge_id, func.count(func.distinct(ChallengeSubmission.user_id)))
            .where(ChallengeSubmission.challenge_id.in_(challenge_ids), ChallengeSubmission.is_correct.is_(True))
            .group_by(ChallengeSubmission.challenge_id)
        ).all()
    )
    out = {}
    for cid, attempts, users in rows:
        solved = solves.get(cid, 0)
        out[cid] = {
            "attempts": attempts,
            "participants": users,
            "solves": solved,
            "success_rate": round(100 * solved / users, 1) if users else 0.0,
        }
    return out


def manage_card(challenge: Challenge, stats=None) -> dict:
    return {
        "id": challenge.id,
        "slug": challenge.slug,
        "title": challenge.title,
        "summary": challenge.summary,
        "category": challenge.category,
        "category_label": category_label(challenge.category),
        "difficulty": challenge.difficulty,
        "points": challenge.points,
        "status": challenge.status,
        "has_flag": bool(challenge.flag_hash),
        "hint_count": len(challenge.hints),
        "author": {"id": challenge.author_id, "name": challenge.author.full_name if challenge.author else None},
        "updated_at": iso(challenge.updated_at),
        "published_at": iso(challenge.published_at),
        "stats": stats or {"attempts": 0, "participants": 0, "solves": 0, "success_rate": 0.0},
    }


def manage_detail(challenge: Challenge) -> dict:
    data = manage_card(challenge, _stats([challenge.id]).get(challenge.id))
    data.update(
        description=challenge.description,
        flag_case_sensitive=challenge.flag_case_sensitive,
        hints=[{"id": h.id, "position": i + 1, "content": h.content, "cost": h.cost} for i, h in enumerate(challenge.hints)],
        approvals=_approvals(challenge.id),
    )
    return data


def _approvals(challenge_id: int) -> list[dict]:
    rows = db.session.execute(
        db.select(ContentApproval, User.full_name)
        .outerjoin(User, User.id == ContentApproval.actor_id)
        .where(ContentApproval.content_type == "challenge", ContentApproval.content_id == challenge_id)
        .order_by(ContentApproval.created_at.desc(), ContentApproval.id.desc())
    ).all()
    return [{"action": r.action, "actor": name, "note": r.note, "created_at": iso(r.created_at)} for r, name in rows]


# --------------------------------------------------------------------------- challenges
def all_cards(author_id=None, status=None) -> list[dict]:
    query = db.select(Challenge).where(Challenge.deleted_at.is_(None))
    if author_id is not None:
        query = query.where(Challenge.author_id == author_id)
    if status:
        query = query.where(Challenge.status == status)
    challenges = list(db.session.execute(query.order_by(Challenge.updated_at.desc())).unique().scalars())
    stats = _stats([c.id for c in challenges])
    return [manage_card(c, stats.get(c.id)) for c in challenges]


def list_managed(user, status=None) -> list[dict]:
    return all_cards(None if _is_admin(user) else user.id, status)


def _apply_flag(challenge: Challenge, data: dict) -> None:
    case_sensitive = data.get("flag_case_sensitive", challenge.flag_case_sensitive)
    if data.get("flag"):
        challenge.flag_hash = hash_flag(data["flag"], case_sensitive)
        challenge.flag_case_sensitive = case_sensitive
    elif "flag_case_sensitive" in data and case_sensitive != challenge.flag_case_sensitive:
        raise ApiError(
            422, "validation_error", "Validation failed.",
            {"flag": ["Enter the flag again when changing case sensitivity."]},
        )


def create(user, data: dict) -> Challenge:
    challenge = Challenge(
        slug=_unique_slug(Challenge, data["title"]),
        author_id=user.id,
        status=ContentStatus.DRAFT.value,
        flag_case_sensitive=data.get("flag_case_sensitive", True),
        **{k: data[k] for k in FIELDS if k in data},
    )
    _apply_flag(challenge, data)
    for position, hint in enumerate(data.get("hints") or []):
        challenge.hints.append(ChallengeHint(position=position, content=hint["content"], cost=hint.get("cost", 0)))
    db.session.add(challenge)
    db.session.flush()
    audit_service.record("ctf.challenge_created", actor_id=user.id, target_type="challenge", target_id=challenge.id)
    db.session.commit()
    return challenge


def update(user, challenge_id: int, data: dict) -> Challenge:
    challenge = get_editable(user, challenge_id)
    if "title" in data and data["title"] != challenge.title and challenge.status != ContentStatus.PUBLISHED.value:
        challenge.slug = _unique_slug(Challenge, data["title"], exclude_id=challenge.id)
    for key in FIELDS:
        if key in data:
            setattr(challenge, key, data[key])
    _apply_flag(challenge, data)
    challenge.updated_at = utcnow()
    audit_service.record(
        "ctf.challenge_updated", actor_id=user.id, target_type="challenge", target_id=challenge.id,
        details={"fields": sorted(k for k in data if k != "flag"), "flag_changed": bool(data.get("flag"))},
    )
    db.session.commit()
    return challenge


def archive(user, challenge_id: int) -> None:
    challenge = get_managed(user, challenge_id)
    if not _is_admin(user) and challenge.status not in EDITABLE_BY_INSTRUCTOR:
        raise ApiError(409, "content_locked", "Ask an administrator to archive a submitted or published challenge.")
    challenge.status = ContentStatus.ARCHIVED.value
    challenge.deleted_at = utcnow()
    audit_service.record("ctf.challenge_archived", actor_id=user.id, target_type="challenge", target_id=challenge.id)
    db.session.commit()


# --------------------------------------------------------------------------- hints
def _touch(challenge: Challenge) -> None:
    challenge.updated_at = utcnow()


def add_hint(user, challenge_id: int, data: dict) -> Challenge:
    challenge = get_editable(user, challenge_id)
    position = max((h.position for h in challenge.hints), default=-1) + 1
    challenge.hints.append(ChallengeHint(position=position, content=data["content"], cost=data.get("cost", 0)))
    _touch(challenge)
    db.session.commit()
    return challenge


def _hint(user, hint_id: int) -> tuple[ChallengeHint, Challenge]:
    hint = db.session.get(ChallengeHint, hint_id)
    if hint is None:
        raise ApiError(404, "not_found", "Hint not found.")
    return hint, get_editable(user, hint.challenge_id)


def update_hint(user, hint_id: int, data: dict) -> Challenge:
    hint, challenge = _hint(user, hint_id)
    for key in ("content", "cost"):
        if key in data:
            setattr(hint, key, data[key])
    _touch(challenge)
    db.session.commit()
    return challenge


def delete_hint(user, hint_id: int) -> Challenge:
    hint, challenge = _hint(user, hint_id)
    challenge.hints.remove(hint)
    _touch(challenge)
    db.session.commit()
    return challenge


# --------------------------------------------------------------------------- review workflow
def _approval(challenge: Challenge, action: str, actor, note: str = "") -> None:
    db.session.add(ContentApproval(content_type="challenge", content_id=challenge.id, action=action, actor_id=actor.id, note=note))
    audit_service.record(f"ctf.challenge_{action}", actor_id=actor.id, target_type="challenge", target_id=challenge.id)


def _ready(challenge: Challenge) -> None:
    missing = []
    if not challenge.flag_hash:
        missing.append("a flag")
    if not (challenge.description or "").strip():
        missing.append("a description")
    if missing:
        raise ApiError(409, "challenge_incomplete", f"Add {' and '.join(missing)} first.")


def submit(user, challenge_id: int, note: str = "") -> Challenge:
    challenge = get_managed(user, challenge_id)
    if challenge.status not in EDITABLE_BY_INSTRUCTOR:
        raise ApiError(409, "invalid_status", f"A {challenge.status} challenge cannot be submitted.")
    _ready(challenge)
    challenge.status = ContentStatus.PENDING_REVIEW.value
    _approval(challenge, "submitted", user, note)
    notification_service.notify_admins(
        NotificationType.CONTENT_REVIEW, f"Challenge submitted for review: {challenge.title}",
        f"Submitted by {user.full_name}." + (f" Note: {note}" if note else ""),
        "/app/admin/challenges", exclude_id=user.id,
    )
    db.session.commit()
    return challenge


def review(admin, challenge_id: int, decision: str, note: str = "") -> Challenge:
    challenge = _get(challenge_id)
    if challenge.status not in {ContentStatus.PENDING_REVIEW.value, *EDITABLE_BY_INSTRUCTOR}:
        raise ApiError(409, "invalid_status", f"A {challenge.status} challenge cannot be reviewed.")
    if decision == "approve":
        _ready(challenge)
        challenge.status = ContentStatus.PUBLISHED.value
        challenge.published_at = challenge.published_at or utcnow()
        _approval(challenge, "approved", admin, note)
    else:
        if not note.strip():
            raise ApiError(422, "validation_error", "Validation failed.", {"note": ["Explain why the challenge was rejected."]})
        challenge.status = ContentStatus.REJECTED.value
        _approval(challenge, "rejected", admin, note)
    if challenge.author_id and challenge.author_id != admin.id:
        approved = decision == "approve"
        notification_service.notify(
            challenge.author_id, NotificationType.CONTENT_REVIEW,
            f"Challenge {'approved and published' if approved else 'needs changes'}: {challenge.title}",
            note or None, "/app/instructor/challenges",
        )
    db.session.commit()
    return challenge


def unpublish(admin, challenge_id: int, note: str = "") -> Challenge:
    challenge = _get(challenge_id)
    if challenge.status != ContentStatus.PUBLISHED.value:
        raise ApiError(409, "invalid_status", "Only published challenges can be unpublished.")
    challenge.status = ContentStatus.DRAFT.value
    _approval(challenge, "unpublished", admin, note)
    if challenge.author_id and challenge.author_id != admin.id:
        notification_service.notify(
            challenge.author_id, NotificationType.CONTENT_REVIEW, f"Challenge unpublished: {challenge.title}",
            note or None, "/app/instructor/challenges",
        )
    db.session.commit()
    return challenge


def submissions(user, challenge_id: int, limit: int = 50) -> list[dict]:
    """Recent attempts for the author/admin. Correct answers carry no text."""
    challenge = get_managed(user, challenge_id)
    rows = db.session.execute(
        db.select(ChallengeSubmission, User.full_name)
        .join(User, User.id == ChallengeSubmission.user_id)
        .where(ChallengeSubmission.challenge_id == challenge.id)
        .order_by(ChallengeSubmission.created_at.desc(), ChallengeSubmission.id.desc())
        .limit(limit)
    ).all()
    return [
        {
            "id": s.id,
            "user": name,
            "correct": s.is_correct,
            "submitted": s.submitted_preview,
            "points_awarded": s.points_awarded,
            "created_at": iso(s.created_at),
        }
        for s, name in rows
    ]
