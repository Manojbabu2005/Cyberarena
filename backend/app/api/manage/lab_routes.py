"""
FILE: app/api/manage/lab_routes.py

PURPOSE:
    Lab management API (/api/v1/manage). @roles_required gates by role;
    lab_authoring_service checks ownership and edit locks. Fixed answers are
    write-only.

ENDPOINTS:
  Instructor or admin
    GET    /labs/options               templates, categories, courses, maximums
    GET    /labs                       ?status=
    POST   /labs                       create (draft) incl. tasks
    GET    /labs/<id>                  PATCH /labs/<id>        DELETE /labs/<id> (archive)
    POST   /labs/<id>/submit           {note}
    GET    /labs/<id>/sessions         usage of this lab
  Admin only
    POST   /labs/<id>/review           {decision, note}
    POST   /labs/<id>/unpublish        {note}
    GET    /lab-sessions               everything running now
    POST   /lab-sessions/<id>/stop
"""
from flask import Blueprint, request
from flask_jwt_extended import current_user

from app.schemas.lab import LabSchema
from app.schemas.learning import ManageQuerySchema, NoteSchema, ReviewSchema
from app.security.decorators import roles_required
from app.services import lab_authoring_service as L
from app.utils.responses import success

manage_labs_bp = Blueprint("manage_labs", __name__, url_prefix="/manage")
STAFF = ("instructor", "admin")


def _body(schema, partial=False):
    return schema.load(request.get_json(silent=True) or {}, partial=partial)


def _detail(lab):
    return {"lab": L.manage_detail(lab)}


@manage_labs_bp.get("/labs/options")
@roles_required(*STAFF)
def lab_options():
    return success(L.options(current_user))


@manage_labs_bp.get("/labs")
@roles_required(*STAFF)
def list_labs():
    return success({"labs": L.list_managed(current_user, **ManageQuerySchema().load(request.args))})


@manage_labs_bp.post("/labs")
@roles_required(*STAFF)
def create_lab():
    return success(_detail(L.create(current_user, _body(LabSchema()))), "Lab created.", 201)


@manage_labs_bp.get("/labs/<int:lab_id>")
@roles_required(*STAFF)
def get_lab(lab_id):
    return success(_detail(L.get_managed(current_user, lab_id)))


@manage_labs_bp.patch("/labs/<int:lab_id>")
@roles_required(*STAFF)
def update_lab(lab_id):
    # Partial for the lab's own fields only; every listed task must be complete.
    top_level = tuple(LabSchema().fields)
    return success(_detail(L.update(current_user, lab_id, _body(LabSchema(), partial=top_level))), "Lab updated.")


@manage_labs_bp.delete("/labs/<int:lab_id>")
@roles_required(*STAFF)
def archive_lab(lab_id):
    L.archive(current_user, lab_id)
    return success(None, "Lab archived.")


@manage_labs_bp.post("/labs/<int:lab_id>/submit")
@roles_required(*STAFF)
def submit_lab(lab_id):
    return success(_detail(L.submit(current_user, lab_id, _body(NoteSchema())["note"])), "Submitted for review.")


@manage_labs_bp.get("/labs/<int:lab_id>/sessions")
@roles_required(*STAFF)
def lab_sessions(lab_id):
    return success({"sessions": L.lab_sessions(current_user, lab_id)})


@manage_labs_bp.post("/labs/<int:lab_id>/review")
@roles_required("admin")
def review_lab(lab_id):
    data = _body(ReviewSchema())
    lab = L.review(current_user, lab_id, data["decision"], data["note"])
    return success(_detail(lab), "Lab published." if data["decision"] == "approve" else "Lab rejected.")


@manage_labs_bp.post("/labs/<int:lab_id>/unpublish")
@roles_required("admin")
def unpublish_lab(lab_id):
    return success(_detail(L.unpublish(current_user, lab_id, _body(NoteSchema())["note"])), "Lab unpublished.")


@manage_labs_bp.get("/lab-sessions")
@roles_required("admin")
def active_sessions():
    return success({"sessions": L.active_sessions()})


@manage_labs_bp.post("/lab-sessions/<public_id>/stop")
@roles_required("admin")
def stop_session(public_id):
    return success({"session": L.admin_stop(current_user, public_id)}, "Lab session stopped.")
