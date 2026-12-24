"""
FILE: app/services/achievement_service.py

PURPOSE:
    Badges, bonus points and levels (spec 8.3).

FLOW:
    learning / quiz / ctf / lab service saves the real event and commits
        └─> award(user_id)   measure → insert user_achievements → ledger → notify
                             in its own transaction

KEY CONCEPTS:
    * Nothing is awarded by hand. Every badge is "metric >= threshold" and
      METRICS counts existing rows (lesson_progress, quiz_attempts, ...).
    * award() runs after the learning action is saved, so a problem here can
      never undo a completed lesson. A missed badge is caught up by the next
      event or when the achievements page is opened.
    * award() takes the learner lock, so parallel requests cannot pay twice;
      the UNIQUE constraints are the second barrier.
    * Bonus points are points_transactions rows. They do not count towards the
      "points_earned" metric, so one badge can never trigger another.
    * Same rule as for challenges: staff accounts do not earn points or badges.

MODIFICATION NOTES:
    New metric: add it to Metric.LABELS and METRICS. New default badge: DEFAULTS.
"""
from datetime import timedelta

from flask import current_app
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.errors import ApiError
from app.extensions import db
from app.models import (
    Achievement,
    BadgeCategory,
    Challenge,
    ChallengeSubmission,
    Enrollment,
    LabSession,
    LabSessionStatus,
    LessonProgress,
    Metric,
    NotificationType,
    PointsTransaction,
    Profile,
    QuizAttempt,
    RoleName,
    User,
    UserAchievement,
)
from app.services import audit_service, notification_service
from app.services.progress import lock_learner, streaks
from app.utils.content import slugify
from app.utils.time import as_utc, iso, utcnow

BONUS_REASON = "achievement"
LINK = "/app/student/achievements"

# slug, title, description, category, metric, threshold, bonus points
DEFAULTS = [
    ("first-steps", "First Steps", "Complete your first lesson.", "learning", "lessons_completed", 1, 10),
    ("steady-learner", "Steady Learner", "Complete 10 lessons.", "learning", "lessons_completed", 10, 25),
    ("bookworm", "Bookworm", "Complete 50 lessons.", "learning", "lessons_completed", 50, 100),
    ("quiz-taker", "Quiz Taker", "Pass 5 different quizzes.", "learning", "quizzes_passed", 5, 25),
    ("perfectionist", "Perfectionist", "Score 100% on 3 different quizzes.", "learning", "perfect_quizzes", 3, 50),
    ("course-graduate", "Course Graduate", "Complete a whole course.", "learning", "courses_completed", 1, 50),
    ("triple-graduate", "Triple Graduate", "Complete 3 courses.", "learning", "courses_completed", 3, 100),
    ("first-flag", "First Flag", "Solve your first CTF challenge.", "ctf", "challenges_solved", 1, 10),
    ("flag-hunter", "Flag Hunter", "Solve 10 CTF challenges.", "ctf", "challenges_solved", 10, 50),
    ("all-rounder", "All-rounder", "Solve a challenge in 4 different categories.", "ctf", "challenge_categories", 4, 50),
    ("lab-rookie", "Lab Rookie", "Complete your first virtual lab.", "labs", "labs_completed", 1, 10),
    ("lab-regular", "Lab Regular", "Complete 5 different virtual labs.", "labs", "labs_completed", 5, 50),
    ("three-in-a-row", "Three in a Row", "Learn on 3 days in a row.", "streak", "streak_days", 3, 10),
    ("full-week", "Full Week", "Learn on 7 days in a row.", "streak", "streak_days", 7, 30),
    ("full-month", "Full Month", "Learn on 30 days in a row.", "streak", "streak_days", 30, 150),
    ("five-hundred", "Five Hundred", "Earn 500 points in challenges and labs.", "milestone", "points_earned", 500, 50),
]


# --------------------------------------------------------------------------- measuring
def _count(query) -> int:
    return int(db.session.execute(query).scalar_one() or 0)


def _distinct(column, *where) -> int:
    return _count(db.select(func.count(func.distinct(column))).where(*where))


def _streak(user_id: int) -> int:
    profile = db.session.get(Profile, user_id)
    offset = timedelta(minutes=profile.utc_offset_minutes if profile else 0)
    times = db.session.execute(
        db.select(LessonProgress.completed_at).where(LessonProgress.user_id == user_id)
        .union_all(db.select(QuizAttempt.submitted_at).where(QuizAttempt.user_id == user_id))
    ).scalars()
    return streaks({(as_utc(t) + offset).date() for t in times}, (utcnow() + offset).date())["longest_days"]


def _solved(user_id):
    return ChallengeSubmission.user_id == user_id, ChallengeSubmission.is_correct.is_(True)


METRICS = {
    "lessons_completed": lambda u: _distinct(LessonProgress.lesson_id, LessonProgress.user_id == u),
    "quizzes_passed": lambda u: _distinct(QuizAttempt.quiz_id, QuizAttempt.user_id == u, QuizAttempt.passed.is_(True)),
    "perfect_quizzes": lambda u: _distinct(QuizAttempt.quiz_id, QuizAttempt.user_id == u, QuizAttempt.percentage >= 100),
    "courses_completed": lambda u: _distinct(Enrollment.course_id, Enrollment.user_id == u, Enrollment.completed_at.is_not(None)),
    "challenges_solved": lambda u: _distinct(ChallengeSubmission.challenge_id, *_solved(u)),
    "challenge_categories": lambda u: _count(
        db.select(func.count(func.distinct(Challenge.category)))
        .join(ChallengeSubmission, ChallengeSubmission.challenge_id == Challenge.id).where(*_solved(u))),
    "labs_completed": lambda u: _distinct(LabSession.lab_id, LabSession.user_id == u, LabSession.status == LabSessionStatus.COMPLETED),
    "streak_days": _streak,
    "points_earned": lambda u: _count(
        db.select(func.sum(PointsTransaction.amount)).where(PointsTransaction.user_id == u, PointsTransaction.reason != BONUS_REASON)),
}


def measure(user_id: int, metrics) -> dict[str, int]:
    return {metric: METRICS[metric](user_id) for metric in set(metrics)}


def is_eligible(user) -> bool:
    return (user is not None and user.is_active and user.deleted_at is None and user.has_any_role(RoleName.STUDENT.value)
            and not user.has_any_role(RoleName.INSTRUCTOR.value, RoleName.ADMIN.value))


# --------------------------------------------------------------------------- awarding
def _earned_ids(user_id: int) -> set[int]:
    return set(db.session.execute(db.select(UserAchievement.achievement_id).where(UserAchievement.user_id == user_id)).scalars())


def _award(user_id: int) -> list[dict]:
    lock_learner(user_id)
    if not is_eligible(db.session.get(User, user_id)):
        return []
    earned_ids = _earned_ids(user_id)
    open_ = [a for a in db.session.execute(db.select(Achievement).where(Achievement.is_active.is_(True)).order_by(Achievement.id)).scalars()
             if a.id not in earned_ids]
    values = measure(user_id, [a.metric for a in open_])
    new = [a for a in open_ if values[a.metric] >= a.threshold]
    for a in new:
        db.session.add(UserAchievement(user_id=user_id, achievement_id=a.id, value=values[a.metric]))
        if a.points > 0:
            db.session.add(PointsTransaction(user_id=user_id, amount=a.points, reason=BONUS_REASON, source_type="achievement",
                                             source_id=a.id, description=f"Achievement: {a.title}"))
        notification_service.notify(user_id, NotificationType.ACHIEVEMENT, f"Achievement earned: {a.title}",
                                    a.description + (f" +{a.points} points." if a.points else ""), LINK)
    return [{"title": a.title, "description": a.description, "points": a.points} for a in new]


def award(user_id: int) -> list[dict]:
    """Give every achievement this learner has reached. Commits. Call it after the event is saved."""
    try:
        new = _award(user_id)
        db.session.commit()  # also releases the lock when nothing was earned
        return new
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Could not award achievements to user %s", user_id)
        return []


# --------------------------------------------------------------------------- levels
LEVEL_NAMES = ["Newcomer", "Explorer", "Apprentice", "Analyst", "Defender", "Specialist", "Investigator", "Expert", "Master", "Legend"]


def _level_start(level: int) -> int:
    return 50 * level * (level - 1)  # 0, 100, 300, 600, 1000, 1500 ...


def level_for(points: int) -> dict:
    points = max(points, 0)
    level = 1
    while points >= _level_start(level + 1):
        level += 1
    start, following = _level_start(level), _level_start(level + 1)
    return {"level": level, "name": LEVEL_NAMES[min(level, len(LEVEL_NAMES)) - 1], "points": points, "level_start": start,
            "next_level_at": following, "progress_percent": int(100 * (points - start) / (following - start))}


def total_points(user_id: int) -> int:
    return _count(db.select(func.sum(PointsTransaction.amount)).where(PointsTransaction.user_id == user_id))


# --------------------------------------------------------------------------- reading
def _badge(a: Achievement) -> dict:
    return {"id": a.id, "title": a.title, "description": a.description, "category": a.category,
            "category_label": BadgeCategory.LABELS.get(a.category, a.category), "metric": a.metric, "threshold": a.threshold, "points": a.points}


def earned(user_id: int, limit: int | None = None) -> list[dict]:
    rows = db.session.execute(
        db.select(UserAchievement).where(UserAchievement.user_id == user_id)
        .order_by(UserAchievement.earned_at.desc(), UserAchievement.id.desc()).limit(limit)
    ).scalars()
    return [{**_badge(r.achievement), "earned_at": iso(r.earned_at)} for r in rows]


def overview(user) -> dict:
    """The achievements page: every active badge with progress, plus earned ones that were retired."""
    got = {b["id"]: b for b in earned(user.id)}
    active = db.session.execute(
        db.select(Achievement).where(Achievement.is_active.is_(True)).order_by(Achievement.metric, Achievement.threshold)).scalars().all()
    values = measure(user.id, [a.metric for a in active if a.id not in got])
    items = list(got.values())
    for a in active:
        if a.id not in got:
            value = min(values[a.metric], a.threshold)
            items.append({**_badge(a), "earned_at": None, "value": value, "progress_percent": int(100 * value / a.threshold)})
    return {"items": items, "earned_count": len(got), "total": len(items), "eligible": is_eligible(user),
            "level": level_for(total_points(user.id))}


def dashboard_card(user) -> dict:
    active = set(db.session.execute(db.select(Achievement.id).where(Achievement.is_active.is_(True))).scalars())
    got = _earned_ids(user.id)
    return {"level": level_for(total_points(user.id)), "earned_count": len(got), "total": len(active | got), "recent": earned(user.id, 3)}


# --------------------------------------------------------------------------- administration
def _admin_dict(a: Achievement, count: int) -> dict:
    return {**_badge(a), "slug": a.slug, "metric_label": Metric.LABELS.get(a.metric, a.metric), "is_active": a.is_active, "earned_by": count}


def _earned_by(achievement_id: int) -> int:
    return _count(db.select(func.count(UserAchievement.id)).where(UserAchievement.achievement_id == achievement_id))


def list_admin() -> dict:
    counts = dict(db.session.execute(db.select(UserAchievement.achievement_id, func.count()).group_by(UserAchievement.achievement_id)).all())
    rows = db.session.execute(db.select(Achievement).order_by(Achievement.category, Achievement.metric, Achievement.threshold)).scalars()
    return {"achievements": [_admin_dict(a, counts.get(a.id, 0)) for a in rows],
            "metrics": [{"key": k, "label": v} for k, v in Metric.LABELS.items()],
            "categories": [{"key": k, "label": v} for k, v in BadgeCategory.LABELS.items()]}


def _get(achievement_id: int) -> Achievement:
    row = db.session.execute(db.select(Achievement).filter_by(id=achievement_id).with_for_update()).scalar_one_or_none()
    if row is None:
        raise ApiError(404, "not_found", "Achievement not found.")
    return row


def _save(message="An achievement with a very similar title already exists."):
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ApiError(409, "conflict", message)


def create(admin, data: dict) -> dict:
    row = Achievement(**data, slug=slugify(data["title"])[:80])
    db.session.add(row)
    try:
        db.session.flush()
    except IntegrityError:
        db.session.rollback()
        raise ApiError(409, "conflict", "An achievement with a very similar title already exists.")
    audit_service.record("achievement.created", actor_id=admin.id, target_type="achievement", target_id=row.id, details={"title": row.title})
    _save()
    return _admin_dict(row, 0)


def update(admin, achievement_id: int, data: dict) -> dict:
    row = _get(achievement_id)
    count = _earned_by(row.id)
    changed = {k: v for k, v in data.items() if getattr(row, k) != v}
    if count and {"metric", "threshold", "points"} & set(changed):
        # Otherwise two people with the same badge would have done different things for it.
        raise ApiError(409, "already_earned", "Learners already have this badge, so its rule and points are fixed. Switch it off and create a new one.")
    for key, value in changed.items():
        setattr(row, key, value)
    if changed:
        audit_service.record("achievement.updated", actor_id=admin.id, target_type="achievement", target_id=row.id, details={"fields": sorted(changed)})
    _save()
    return _admin_dict(row, count)


def delete(admin, achievement_id: int) -> None:
    row = _get(achievement_id)
    message = "Learners already have this badge. Switch it off instead."
    if _earned_by(row.id):
        raise ApiError(409, "already_earned", message)
    audit_service.record("achievement.deleted", actor_id=admin.id, target_type="achievement", target_id=row.id, details={"title": row.title})
    db.session.delete(row)
    _save(message)


def seed_defaults() -> int:
    """Create the default badges that do not exist yet; edited ones are left alone."""
    existing = set(db.session.execute(db.select(Achievement.slug)).scalars())
    new = [Achievement(slug=s, title=t, description=d, category=c, metric=m, threshold=n, points=p)
           for s, t, d, c, m, n, p in DEFAULTS if s not in existing]
    db.session.add_all(new)
    db.session.commit()
    return len(new)
