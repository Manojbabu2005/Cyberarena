"""
FILE: app/api/ctf/routes.py

PURPOSE:
    Student-facing CTF API (/api/v1/ctf). Any signed-in user can browse
    published challenges and submit flags; only students earn points (see
    ctf_service.can_score).

ENDPOINTS:
    GET  /challenges                ?category=&difficulty=&status=solved|unsolved&search=
    GET  /challenges/<slug>         detail; locked hints show only their cost
    POST /challenges/<slug>/hints/<hint_id>/unlock
    POST /challenges/<slug>/submit  {flag}       rate limited per user
    GET  /submissions               ?page=&per_page=   my submission history
    GET  /points                    my points ledger
    GET  /leaderboard               ?period=all|weekly&limit=

RATE LIMITING:
    Flag submissions are limited per *user* (not per IP: a whole college can
    share one public IP) to 10 a minute and 100 an hour, which makes brute
    forcing a flag impractical while leaving room for honest typos.
"""
from flask import Blueprint, request
from flask_jwt_extended import current_user

from app.extensions import limiter
from app.schemas.ctf import ChallengeQuerySchema, FlagSubmissionSchema, HistoryQuerySchema, LeaderboardQuerySchema
from app.security.decorators import auth_required
from app.services import ctf_service, leaderboard_service
from app.utils.responses import success

ctf_bp = Blueprint("ctf", __name__, url_prefix="/ctf")


def _user_key() -> str:
    return f"user:{current_user.id}"


@ctf_bp.get("/challenges")
@auth_required
def list_challenges():
    return success(ctf_service.list_challenges(current_user, **ChallengeQuerySchema().load(request.args)))


@ctf_bp.get("/challenges/<slug>")
@auth_required
def challenge(slug):
    return success({"challenge": ctf_service.challenge_detail(current_user, slug)})


@ctf_bp.post("/challenges/<slug>/hints/<int:hint_id>/unlock")
@auth_required
@limiter.limit("30 per minute", key_func=_user_key)
def unlock_hint(slug, hint_id):
    return success({"hint": ctf_service.unlock_hint(current_user, slug, hint_id)}, "Hint unlocked.")


@ctf_bp.post("/challenges/<slug>/submit")
@auth_required
@limiter.limit("10 per minute; 100 per hour", key_func=_user_key)
def submit(slug):
    data = FlagSubmissionSchema().load(request.get_json(silent=True) or {})
    result = ctf_service.submit_flag(current_user, slug, data["flag"])
    return success({"result": result}, result["message"])


@ctf_bp.get("/submissions")
@auth_required
def submissions():
    return success(ctf_service.my_submissions(current_user, **HistoryQuerySchema().load(request.args)))


@ctf_bp.get("/points")
@auth_required
def points():
    return success({"total": ctf_service.total_points(current_user.id), "transactions": ctf_service.points_history(current_user)})


@ctf_bp.get("/leaderboard")
@auth_required
def leaderboard():
    params = LeaderboardQuerySchema().load(request.args)
    return success(leaderboard_service.leaderboard(current_user, params["period"], params["limit"]))
