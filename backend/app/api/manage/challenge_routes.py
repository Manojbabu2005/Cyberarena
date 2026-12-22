"""
FILE: app/api/manage/challenge_routes.py

PURPOSE:
    Challenge management API for instructors and admins (/api/v1/manage).
    @roles_required gates by role; ctf_authoring_service checks ownership
    (instructors only see their own challenges) and edit locks.
    The flag is write-only: no response ever contains it or its hash.

ENDPOINTS:
  Instructor or admin
    GET    /challenges                 ?status=
    POST   /challenges                 create (draft) incl. flag and hints
    GET    /challenges/<id>            full detail, stats, review history
    PATCH  /challenges/<id>            edit (omit flag to keep it)
    DELETE /challenges/<id>            archive
    POST   /challenges/<id>/submit     {note}  -> pending_review
    GET    /challenges/<id>/submissions          recent attempts
    POST   /challenges/<id>/hints      PATCH /challenge-hints/<id>   DELETE /challenge-hints/<id>
  Admin only
    POST   /challenges/<id>/review     {decision: approve|reject, note}
    POST   /challenges/<id>/unpublish  {note}
"""
from flask import Blueprint, request
from flask_jwt_extended import current_user

from app.schemas.ctf import ChallengeSchema, ChallengeUpdateSchema, HintSchema
from app.schemas.learning import ManageQuerySchema, NoteSchema, ReviewSchema
from app.security.decorators import roles_required
from app.services import ctf_authoring_service as C
from app.utils.responses import success

manage_ctf_bp = Blueprint("manage_ctf", __name__, url_prefix="/manage")
STAFF = ("instructor", "admin")


def _body(schema, partial=False):
    return schema.load(request.get_json(silent=True) or {}, partial=partial)


def _detail(challenge):
    return {"challenge": C.manage_detail(challenge)}


@manage_ctf_bp.get("/challenges")
@roles_required(*STAFF)
def list_challenges():
    params = ManageQuerySchema().load(request.args)
    return success({"challenges": C.list_managed(current_user, **params)})


@manage_ctf_bp.post("/challenges")
@roles_required(*STAFF)
def create_challenge():
    return success(_detail(C.create(current_user, _body(ChallengeSchema()))), "Challenge created.", 201)


@manage_ctf_bp.get("/challenges/<int:challenge_id>")
@roles_required(*STAFF)
def get_challenge(challenge_id):
    return success(_detail(C.get_managed(current_user, challenge_id)))


@manage_ctf_bp.patch("/challenges/<int:challenge_id>")
@roles_required(*STAFF)
def update_challenge(challenge_id):
    data = _body(ChallengeUpdateSchema(), partial=True)
    return success(_detail(C.update(current_user, challenge_id, data)), "Challenge updated.")


@manage_ctf_bp.delete("/challenges/<int:challenge_id>")
@roles_required(*STAFF)
def archive_challenge(challenge_id):
    C.archive(current_user, challenge_id)
    return success(None, "Challenge archived.")


@manage_ctf_bp.post("/challenges/<int:challenge_id>/submit")
@roles_required(*STAFF)
def submit_challenge(challenge_id):
    return success(_detail(C.submit(current_user, challenge_id, _body(NoteSchema())["note"])), "Submitted for review.")


@manage_ctf_bp.get("/challenges/<int:challenge_id>/submissions")
@roles_required(*STAFF)
def challenge_submissions(challenge_id):
    return success({"submissions": C.submissions(current_user, challenge_id)})


@manage_ctf_bp.post("/challenges/<int:challenge_id>/hints")
@roles_required(*STAFF)
def add_hint(challenge_id):
    return success(_detail(C.add_hint(current_user, challenge_id, _body(HintSchema()))), "Hint added.", 201)


@manage_ctf_bp.patch("/challenge-hints/<int:hint_id>")
@roles_required(*STAFF)
def update_hint(hint_id):
    return success(_detail(C.update_hint(current_user, hint_id, _body(HintSchema(), partial=True))), "Hint updated.")


@manage_ctf_bp.delete("/challenge-hints/<int:hint_id>")
@roles_required(*STAFF)
def delete_hint(hint_id):
    return success(_detail(C.delete_hint(current_user, hint_id)), "Hint deleted.")


@manage_ctf_bp.post("/challenges/<int:challenge_id>/review")
@roles_required("admin")
def review_challenge(challenge_id):
    data = _body(ReviewSchema())
    challenge = C.review(current_user, challenge_id, data["decision"], data["note"])
    return success(_detail(challenge), "Challenge published." if data["decision"] == "approve" else "Challenge rejected.")


@manage_ctf_bp.post("/challenges/<int:challenge_id>/unpublish")
@roles_required("admin")
def unpublish_challenge(challenge_id):
    return success(_detail(C.unpublish(current_user, challenge_id, _body(NoteSchema())["note"])), "Challenge unpublished.")
