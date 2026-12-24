"""
FILE: app/services/student_analytics_service.py

PURPOSE:
    "My analytics" (spec Part 14, student): points earned, learning activity,
    quiz performance per course, challenge performance per category, lab
    completion and course progress of the signed-in learner.

RULES:
    * Only rows of this user are read; there is no user id parameter.
    * "No data yet" is null, never 0 %.
    * The charts cover the chosen period; the tables cover all time. The page
      says which is which.
"""
from collections import defaultdict
from datetime import timedelta

from sqlalchemy import func

from app.extensions import db
from app.models import Challenge, ChallengeSubmission, ContentStatus, CtfCategory, Lab, LabSession, LabSessionStatus, PointsTransaction
from app.services import achievement_service
from app.services.analytics_service import _daily, _period, percent
from app.services.dashboard_service import _attempts, _completions
from app.services.learning_service import my_enrollments
from app.utils.time import as_utc

PUBLISHED = ContentStatus.PUBLISHED.value


def _daily_points(user_id, days, offset, first, since) -> list[dict]:
    totals = defaultdict(int)
    for amount, at in db.session.execute(
        db.select(PointsTransaction.amount, PointsTransaction.created_at)
        .where(PointsTransaction.user_id == user_id, PointsTransaction.created_at >= since)):
        totals[(as_utc(at) + offset).date()] += amount
    dates = [first + timedelta(days=i) for i in range(days)]
    return [{"date": d.isoformat(), "count": totals.get(d, 0)} for d in dates]


def _quizzes_by_course(attempts) -> list[dict]:
    courses: dict[str, dict] = {}
    for _at, pct, passed, quiz_id, _title, _lesson, slug, course_title in attempts:
        c = courses.setdefault(slug, {"slug": slug, "title": course_title, "attempts": 0, "best": {}, "passed": set()})
        c["attempts"] += 1
        c["best"][quiz_id] = max(c["best"].get(quiz_id, 0), pct)
        if passed:
            c["passed"].add(quiz_id)
    return [{"slug": c["slug"], "title": c["title"], "attempts": c["attempts"], "quizzes": len(c["best"]), "passed": len(c["passed"]),
             "average_best": round(sum(c["best"].values()) / len(c["best"]), 1)} for c in sorted(courses.values(), key=lambda c: c["title"].lower())]


def _challenges_by_category(user_id) -> list[dict]:
    available = dict(db.session.execute(db.select(Challenge.category, func.count()).where(
        Challenge.status == PUBLISHED, Challenge.deleted_at.is_(None)).group_by(Challenge.category)).all())
    correct = ChallengeSubmission.is_correct
    mine = {row[0]: row[1:] for row in db.session.execute(
        db.select(Challenge.category, func.count(ChallengeSubmission.id), func.count(func.distinct(db.case((correct.is_(True), Challenge.id)))),
                  func.count(db.case((correct.is_(True), 1))))
        .join(Challenge, Challenge.id == ChallengeSubmission.challenge_id)
        .where(ChallengeSubmission.user_id == user_id, Challenge.status == PUBLISHED, Challenge.deleted_at.is_(None)).group_by(Challenge.category))}
    return [{"category": slug, "label": label, "available": available[slug], "attempts": mine.get(slug, (0, 0, 0))[0], "solved": mine.get(slug, (0, 0, 0))[1],
             "accuracy": percent(mine[slug][2], mine[slug][0]) if slug in mine else None}
            for slug, label in CtfCategory.LABELS.items() if slug in available]


def _labs(user_id) -> dict:
    ended = db.session.execute(db.select(LabSession.lab_id, LabSession.status, LabSession.score_percent).where(
        LabSession.user_id == user_id, LabSession.ended_at.is_not(None), LabSession.status != LabSessionStatus.FAILED)).all()
    best: dict[int, float] = {}
    for lab_id, _status, score in ended:
        best[lab_id] = max(best.get(lab_id, 0), score or 0)
    return {"available": db.session.execute(db.select(func.count(Lab.id)).where(Lab.status == PUBLISHED, Lab.deleted_at.is_(None))).scalar_one(),
            "sessions": len(ended), "tried": len(best), "completed": len({i for i, status, _ in ended if status == LabSessionStatus.COMPLETED}),
            "average_best_score": round(sum(best.values()) / len(best), 1) if best else None}


def overview(user, days: int, offset_minutes: int = 0) -> dict:
    offset, first, since = _period(days, offset_minutes)
    completions, attempts = _completions(user.id), _attempts(user.id)
    times = [r[0] for r in completions] + [r[0] for r in attempts]
    return {
        "days": days,
        "level": achievement_service.level_for(achievement_service.total_points(user.id)),
        "points": _daily_points(user.id, days, offset, first, since),
        "activity": _daily([t for t in times if as_utc(t) >= since], days, offset, first),
        "courses": [{"slug": c["slug"], "title": c["title"], "progress_percent": c["enrollment"]["progress_percent"],
                     "completed_lessons": c["enrollment"]["completed_lessons"], "total_lessons": c["enrollment"]["total_lessons"]}
                    for c in my_enrollments(user)],
        "quizzes": _quizzes_by_course(attempts),
        "challenges": _challenges_by_category(user.id),
        "labs": _labs(user.id),
    }
