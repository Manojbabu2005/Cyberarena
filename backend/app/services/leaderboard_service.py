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
    Ranks are computed in Python over all scorers. That is simple and fine for
    a college deployment (thousands of users); a large platform would use a
    SQL window function (RANK() OVER ...) or a cached materialised view.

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


def _standings(period: str = "all", viewer_id=None) -> list[dict]:
    """Every scorer, ordered by rank. Hidden users are only kept for the viewer."""
    since = _since(period)
    points = (
        db.select(
            PointsTransaction.user_id.label("user_id"),
            func.sum(PointsTransaction.amount).label("points"),
            func.max(PointsTransaction.created_at).label("last_award"),
        )
        .group_by(PointsTransaction.user_id)
    )
    if since is not None:
        points = points.where(PointsTransaction.created_at >= since)
    points = points.subquery()

    solves = db.select(
        ChallengeSubmission.user_id.label("user_id"),
        func.count(func.distinct(ChallengeSubmission.challenge_id)).label("solved"),
    ).where(ChallengeSubmission.is_correct.is_(True), ChallengeSubmission.points_awarded > 0)
    if since is not None:
        solves = solves.where(ChallengeSubmission.created_at >= since)
    solves = solves.group_by(ChallengeSubmission.user_id).subquery()

    rows = db.session.execute(
        db.select(User, points.c.points, points.c.last_award, solves.c.solved, Profile.show_on_leaderboard, Profile.is_public)
        .join(points, points.c.user_id == User.id)
        .outerjoin(solves, solves.c.user_id == User.id)
        .outerjoin(Profile, Profile.user_id == User.id)
        .where(User.is_active.is_(True), User.deleted_at.is_(None), points.c.points > 0)
    ).all()

    ordered = sorted(rows, key=lambda r: (-int(r.points), r.last_award, r[0].id))
    result, rank = [], 0
    for user, pts, _last, solved, visible, public in ordered:
        visible = True if visible is None else bool(visible)
        if not visible and user.id != viewer_id:
            continue
        # Ranks count visible users only, so everyone sees the same numbers.
        # A hidden viewer gets the rank they *would* have, without taking a
        # place from anyone else.
        if visible:
            rank += 1
        result.append(
            {
                "rank": rank if visible else rank + 1,
                "user_id": user.id,
                "name": user.full_name,
                "avatar_url": user.profile.avatar_url if user.profile else None,
                "points": int(pts),
                "solved": int(solved or 0),
                "is_me": user.id == viewer_id,
                "hidden": not visible,
                "has_profile": bool(public),
            }
        )
    return result


def leaderboard(viewer, period: str = "all", limit: int = 50) -> dict:
    standings = _standings(period, viewer.id)
    me = next((row for row in standings if row["is_me"]), None)
    public = [row for row in standings if not row["hidden"]]
    return {
        "period": period,
        "entries": public[:limit],
        "me": me,
        "total_ranked": len(public),
    }


def rank_of(user_id: int, period: str = "all"):
    row = next((r for r in _standings(period, user_id) if r["is_me"]), None)
    return row["rank"] if row else None
