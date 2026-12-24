"""
FILE: app/services/leaderboard_service.py

PURPOSE:
    Rankings built from the points_transactions ledger (Phase 5).

RULES:
    * Score = SUM(points_transactions.amount), all time or over the last
      7 days ("weekly" is a rolling window, so it never depends on a time
      zone or on which day the week starts).
    * Ties are broken by who reached the score first (earliest latest-award
      time), then by user id, so every rank is unique and stable.
    * Only active, non-deleted users with points appear. Users who turned
      off "Show me on leaderboards" (profiles.show_on_leaderboard) are left
      out of everyone else's view and do not take a rank; they still see
      the rank they would have.
    * Only the display name and avatar are exposed, never e-mail addresses.

SCALE NOTE:
    The database does the sorting and counting; only the rows shown are sent
    to Python. With 2,000 learners this made the page about 10 times faster
    than ranking everyone in Python (docs/TESTING_REPORT.md).

CONNECTIONS:
    api/ctf/routes.py (GET /ctf/leaderboard), ctf_service.summary,
    dashboard_service.
"""
from datetime import timedelta

from sqlalchemy import func

from app.extensions import db
from app.models import ChallengeSubmission, PointsTransaction, Profile, User
from app.utils.time import utcnow

PERIODS = ("all", "weekly")


def _since(period: str):
    return utcnow() - timedelta(days=7) if period == "weekly" else None


def _scores(period: str):
    """One row per scorer: points, time of the last award, name and privacy settings."""
    since = _since(period)
    points = db.select(
        PointsTransaction.user_id.label("user_id"),
        func.sum(PointsTransaction.amount).label("points"),
        func.max(PointsTransaction.created_at).label("last_award"),
    ).group_by(PointsTransaction.user_id)
    if since is not None:
        points = points.where(PointsTransaction.created_at >= since)
    points = points.subquery()
    return (
        db.select(
            User.id.label("user_id"), User.full_name.label("name"), points.c.points, points.c.last_award, Profile.avatar_url,
            func.coalesce(Profile.show_on_leaderboard, db.true()).label("visible"),
            func.coalesce(Profile.is_public, db.false()).label("public"),
        )
        .join(points, points.c.user_id == User.id)
        .outerjoin(Profile, Profile.user_id == User.id)
        .where(User.is_active.is_(True), User.deleted_at.is_(None), points.c.points > 0)
    )


def _own_row(user_id: int, period: str):
    """The user's score and rank, or None without points.

    The rank is 1 + the number of *visible* learners ahead. So a hidden user
    gets the rank they would have, without taking a place from anyone else.
    """
    me = _scores(period).where(User.id == user_id).subquery()
    other = _scores(period).subquery()
    ahead = db.or_(
        other.c.points > me.c.points,
        db.and_(other.c.points == me.c.points, other.c.last_award < me.c.last_award),
        db.and_(other.c.points == me.c.points, other.c.last_award == me.c.last_award, other.c.user_id < me.c.user_id),
    )
    rank = db.select(func.count() + 1).select_from(other).where(other.c.visible, ahead).correlate(me).scalar_subquery()
    return db.session.execute(db.select(me, rank.label("rank"))).first()


def _solved(user_ids: list[int], period: str) -> dict[int, int]:
    query = db.select(ChallengeSubmission.user_id, func.count(func.distinct(ChallengeSubmission.challenge_id))).where(
        ChallengeSubmission.user_id.in_(user_ids), ChallengeSubmission.is_correct.is_(True), ChallengeSubmission.points_awarded > 0)
    since = _since(period)
    if since is not None:
        query = query.where(ChallengeSubmission.created_at >= since)
    return dict(db.session.execute(query.group_by(ChallengeSubmission.user_id)).all())


def leaderboard(viewer, period: str = "all", limit: int = 50) -> dict:
    scores = _scores(period).subquery()
    top = db.session.execute(
        db.select(scores).where(scores.c.visible)
        .order_by(scores.c.points.desc(), scores.c.last_award, scores.c.user_id).limit(limit)
    ).all()
    total = db.session.execute(db.select(func.count()).select_from(scores).where(scores.c.visible)).scalar_one()
    me = _own_row(viewer.id, period)
    solved = _solved([row.user_id for row in top] + [viewer.id], period)

    def entry(row, rank):
        return {
            "rank": rank,
            "user_id": row.user_id,
            "name": row.name,
            "avatar_url": row.avatar_url,
            "points": int(row.points),
            "solved": solved.get(row.user_id, 0),
            "is_me": row.user_id == viewer.id,
            "hidden": not row.visible,
            "has_profile": bool(row.public),
        }

    return {
        "period": period,
        "entries": [entry(row, rank) for rank, row in enumerate(top, start=1)],
        "me": entry(me, me.rank) if me else None,
        "total_ranked": total,
    }


def rank_of(user_id: int, period: str = "all"):
    row = _own_row(user_id, period)
    return row.rank if row else None
