"""
FILE: app/services/ctf_service.py

PURPOSE:
    The student side of the CTF system (Phase 5): browsing challenges,
    unlocking hints, submitting flags, submission history and scoring.

FLAG VALIDATION (spec 8.2):
    * The submitted text is normalised (trimmed; lower-cased when the
      challenge is not case sensitive) and checked against a scrypt hash with
      werkzeug's constant-time check_password_hash. The real flag never
      leaves the database, not even as a hash.
    * Every attempt is recorded (right and wrong). Wrong answers keep a short
      preview so instructors can spot common mistakes; correct answers keep
      nothing, because the text *is* the flag.
    * The route is rate limited (see api/ctf/routes.py) to slow brute force.

SCORING:
    * Only students earn points; authors and staff may test their own
      challenges but are never scored ("trivial point farming", 8.2).
    * The award is the challenge's points minus the cost of hints the
      student unlocked, never below zero.
    * Points are a PointsTransaction row. Its UNIQUE constraint means a second
      correct submission (or two racing requests) can never award twice; the
      IntegrityError is turned into "already solved".

CONNECTIONS:
    models/ctf.py, api/ctf/routes.py, leaderboard_service.py,
    notification_service.py, dashboard_service.py.
"""
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app.errors import ApiError
from app.extensions import db
from app.models import (
    Challenge,
    ChallengeSubmission,
    ContentStatus,
    CtfCategory,
    HintUnlock,
    NotificationType,
    PointsTransaction,
)
from app.models.user import RoleName
from app.services import achievement_service, notification_service
from app.utils.time import iso

SOLVE_REASON = "challenge_solved"
PREVIEW_CHARS = 60
DIFFICULTY_ORDER = {"beginner": 0, "intermediate": 1, "advanced": 2}


# --------------------------------------------------------------------------- flags
def normalise_flag(flag: str, case_sensitive: bool) -> str:
    flag = (flag or "").strip()
    return flag if case_sensitive else flag.lower()


def hash_flag(flag: str, case_sensitive: bool) -> str:
    return generate_password_hash(normalise_flag(flag, case_sensitive))


def flag_matches(challenge: Challenge, submitted: str) -> bool:
    if not challenge.flag_hash:
        return False
    return check_password_hash(challenge.flag_hash, normalise_flag(submitted, challenge.flag_case_sensitive))


def can_score(user, challenge: Challenge) -> bool:
    """Points are for students only, and never for the challenge's author."""
    return user.has_any_role(RoleName.STUDENT.value) and not user.has_any_role(
        RoleName.INSTRUCTOR.value, RoleName.ADMIN.value
    ) and challenge.author_id != user.id


# --------------------------------------------------------------------------- lookups
def _published():
    return db.select(Challenge).where(
        Challenge.status == ContentStatus.PUBLISHED.value, Challenge.deleted_at.is_(None)
    )


def get_published(slug: str) -> Challenge:
    challenge = db.session.execute(_published().where(Challenge.slug == slug)).unique().scalar_one_or_none()
    if challenge is None:
        raise ApiError(404, "not_found", "Challenge not found.")
    return challenge


def _solved_ids(user_id: int) -> set[int]:
    rows = db.session.execute(
        db.select(ChallengeSubmission.challenge_id).where(
            ChallengeSubmission.user_id == user_id, ChallengeSubmission.is_correct.is_(True)
        )
    ).scalars()
    return set(rows)


def _solve_counts() -> dict[int, int]:
    rows = db.session.execute(
        db.select(ChallengeSubmission.challenge_id, func.count(func.distinct(ChallengeSubmission.user_id)))
        .where(ChallengeSubmission.is_correct.is_(True))
        .group_by(ChallengeSubmission.challenge_id)
    ).all()
    return dict(rows)


def _attempt_counts(user_id: int) -> dict[int, int]:
    rows = db.session.execute(
        db.select(ChallengeSubmission.challenge_id, func.count())
        .where(ChallengeSubmission.user_id == user_id)
        .group_by(ChallengeSubmission.challenge_id)
    ).all()
    return dict(rows)


def _unlocked_hint_ids(user_id: int, challenge: Challenge) -> set[int]:
    hint_ids = [h.id for h in challenge.hints]
    if not hint_ids:
        return set()
    return set(
        db.session.execute(
            db.select(HintUnlock.hint_id).where(HintUnlock.user_id == user_id, HintUnlock.hint_id.in_(hint_ids))
        ).scalars()
    )


def hint_penalty(user_id: int, challenge: Challenge) -> int:
    unlocked = _unlocked_hint_ids(user_id, challenge)
    return sum(h.cost for h in challenge.hints if h.id in unlocked)


def total_points(user_id: int) -> int:
    return int(
        db.session.execute(
            db.select(func.coalesce(func.sum(PointsTransaction.amount), 0)).where(PointsTransaction.user_id == user_id)
        ).scalar_one()
    )


# --------------------------------------------------------------------------- serialisers
def category_label(slug: str) -> str:
    return CtfCategory.LABELS.get(slug, slug)


def card(challenge: Challenge, solved: bool, solves: int, attempts: int) -> dict:
    return {
        "id": challenge.id,
        "slug": challenge.slug,
        "title": challenge.title,
        "summary": challenge.summary,
        "category": challenge.category,
        "category_label": category_label(challenge.category),
        "difficulty": challenge.difficulty,
        "points": challenge.points,
        "hint_count": len(challenge.hints),
        "solves": solves,
        "solved": solved,
        "attempts": attempts,
    }


# --------------------------------------------------------------------------- student API
def list_challenges(user, category=None, difficulty=None, status=None, search=None) -> dict:
    query = _published()
    if category:
        query = query.where(Challenge.category == category)
    if difficulty:
        query = query.where(Challenge.difficulty == difficulty)
    if search:
        term = f"%{search.strip().lower()}%"
        query = query.where(func.lower(Challenge.title).like(term) | func.lower(Challenge.summary).like(term))
    challenges = list(db.session.execute(query).unique().scalars())
    solved, solves, attempts = _solved_ids(user.id), _solve_counts(), _attempt_counts(user.id)
    if status == "solved":
        challenges = [c for c in challenges if c.id in solved]
    elif status == "unsolved":
        challenges = [c for c in challenges if c.id not in solved]
    challenges.sort(key=lambda c: (c.category, DIFFICULTY_ORDER.get(c.difficulty, 9), c.points, c.title))

    all_published = db.session.execute(_published().with_only_columns(Challenge.id, Challenge.category)).all()
    by_category = {}
    for c in all_published:
        entry = by_category.setdefault(c.category, {"slug": c.category, "label": category_label(c.category), "total": 0, "solved": 0})
        entry["total"] += 1
        entry["solved"] += c.id in solved
    return {
        "challenges": [card(c, c.id in solved, solves.get(c.id, 0), attempts.get(c.id, 0)) for c in challenges],
        "categories": [by_category[k] for k in sorted(by_category)],
        "all_categories": [{"slug": k, "label": v} for k, v in CtfCategory.LABELS.items()],
        "summary": summary(user, solved_ids=solved, published=all_published),
    }


def summary(user, solved_ids=None, published=None) -> dict:
    from app.services import leaderboard_service  # local import: leaderboard imports this module

    solved_ids = _solved_ids(user.id) if solved_ids is None else solved_ids
    published = db.session.execute(_published().with_only_columns(Challenge.id)).all() if published is None else published
    published_ids = {c.id for c in published}
    return {
        "points": total_points(user.id),
        "solved": len(solved_ids & published_ids),
        "total_challenges": len(published_ids),
        "rank": leaderboard_service.rank_of(user.id),
        "can_score": user.has_any_role(RoleName.STUDENT.value)
        and not user.has_any_role(RoleName.INSTRUCTOR.value, RoleName.ADMIN.value),
    }


def challenge_detail(user, slug: str) -> dict:
    challenge = get_published(slug)
    solved = challenge.id in _solved_ids(user.id)
    unlocked = _unlocked_hint_ids(user.id, challenge)
    data = card(challenge, solved, _solve_counts().get(challenge.id, 0), _attempt_counts(user.id).get(challenge.id, 0))
    data.update(
        description=challenge.description,
        author=challenge.author.full_name if challenge.author else None,
        # Locked hints expose only their position and cost, never content.
        hints=[
            {
                "id": h.id,
                "position": i + 1,
                "cost": h.cost,
                "unlocked": h.id in unlocked or solved,
                "content": h.content if (h.id in unlocked or solved) else None,
            }
            for i, h in enumerate(challenge.hints)
        ],
        hint_penalty=sum(h.cost for h in challenge.hints if h.id in unlocked),
        can_score=can_score(user, challenge),
        points_awarded=_awarded(user.id, challenge.id),
        submissions=my_submissions(user, challenge_id=challenge.id, per_page=10)["items"],
    )
    return data


def _awarded(user_id: int, challenge_id: int):
    return db.session.execute(
        db.select(PointsTransaction.amount).filter_by(
            user_id=user_id, reason=SOLVE_REASON, source_type="challenge", source_id=challenge_id
        )
    ).scalar_one_or_none()


def unlock_hint(user, slug: str, hint_id: int) -> dict:
    challenge = get_published(slug)
    hint = next((h for h in challenge.hints if h.id == hint_id), None)
    if hint is None:
        raise ApiError(404, "not_found", "Hint not found.")
    solved = challenge.id in _solved_ids(user.id)
    if not solved and hint.id not in _unlocked_hint_ids(user.id, challenge):
        # After solving, hints are free to read and cost nothing.
        db.session.add(HintUnlock(user_id=user.id, hint_id=hint.id))
        try:
            db.session.commit()
        except IntegrityError:  # double click: already unlocked
            db.session.rollback()
    return {"id": hint.id, "content": hint.content, "cost": hint.cost, "unlocked": True}


def submit_flag(user, slug: str, flag: str) -> dict:
    challenge = get_published(slug)
    correct = flag_matches(challenge, flag)
    already = challenge.id in _solved_ids(user.id)
    scoring = can_score(user, challenge)
    awarded = 0

    submission = ChallengeSubmission(
        user_id=user.id,
        challenge_id=challenge.id,
        is_correct=correct,
        submitted_preview=None if correct else (flag or "").strip()[:PREVIEW_CHARS],
    )
    db.session.add(submission)

    if correct and not already and scoring:
        awarded = max(challenge.points - hint_penalty(user.id, challenge), 0)
        db.session.add(
            PointsTransaction(
                user_id=user.id, amount=awarded, reason=SOLVE_REASON, source_type="challenge",
                source_id=challenge.id, description=f"Solved: {challenge.title}",
            )
        )
        submission.points_awarded = awarded
        notification_service.notify(
            user.id, NotificationType.CHALLENGE_SOLVED, f"Challenge solved: {challenge.title}",
            f"+{awarded} points.", f"/app/student/ctf/{challenge.slug}",
        )
    try:
        db.session.commit()
    except IntegrityError:
        # A parallel request already recorded the reward: keep the attempt, no points.
        db.session.rollback()
        db.session.add(ChallengeSubmission(user_id=user.id, challenge_id=challenge.id, is_correct=True))
        db.session.commit()
        awarded, already = 0, True
    new = achievement_service.award(user.id) if correct else []

    if not correct:
        message = "Incorrect flag. Check the format and try again."
    elif already:
        message = "Correct, but you had already solved this challenge. No extra points."
    elif not scoring:
        message = "Correct. Staff and authors can test challenges but do not earn points."
    else:
        message = f"Correct! +{awarded} points."
    return {
        "correct": correct,
        "already_solved": bool(correct and already),
        "points_awarded": awarded,
        "message": message,
        "new_achievements": new,
        "total_points": total_points(user.id),
    }


def my_submissions(user, challenge_id=None, page=1, per_page=20) -> dict:
    query = (
        db.select(ChallengeSubmission, Challenge)
        .join(Challenge, Challenge.id == ChallengeSubmission.challenge_id)
        .where(ChallengeSubmission.user_id == user.id)
    )
    if challenge_id is not None:
        query = query.where(ChallengeSubmission.challenge_id == challenge_id)
    total = db.session.execute(db.select(func.count()).select_from(query.subquery())).scalar_one()
    rows = db.session.execute(
        query.order_by(ChallengeSubmission.created_at.desc(), ChallengeSubmission.id.desc())
        .limit(per_page).offset((page - 1) * per_page)
    ).all()
    return {
        "items": [
            {
                "id": s.id,
                "challenge": {"slug": c.slug, "title": c.title, "category_label": category_label(c.category)},
                "correct": s.is_correct,
                "submitted": s.submitted_preview,  # None for correct answers
                "points_awarded": s.points_awarded,
                "created_at": iso(s.created_at),
            }
            for s, c in rows
        ],
        "pagination": {"page": page, "per_page": per_page, "total": total, "pages": max((total + per_page - 1) // per_page, 1)},
    }


def points_history(user, limit=20) -> list[dict]:
    rows = db.session.execute(
        db.select(PointsTransaction).where(PointsTransaction.user_id == user.id)
        .order_by(PointsTransaction.created_at.desc(), PointsTransaction.id.desc()).limit(limit)
    ).scalars()
    return [{"amount": t.amount, "reason": t.reason, "description": t.description, "created_at": iso(t.created_at)} for t in rows]
