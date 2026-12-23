"""
FILE: app/api/labs/routes.py

PURPOSE:
    Student-facing lab API (/api/v1/labs). Sessions are always looked up by
    owner (lab_service.get_owned): another user's session id returns 404.

ENDPOINTS:
    GET  /catalog                     ?category=&difficulty=&status=&search=
    GET  /catalog/<slug>              definition, limits, my active session
    POST /catalog/<slug>/start        create a session (one active per user)
    GET  /sessions                    ?lab=<slug>   my sessions and results
    GET  /sessions/<id>               live status, tasks, events
    POST /sessions/<id>/stop | /reset
    GET  /sessions/<id>/network       this session's topology
    POST /sessions/<id>/tasks/<task_id>/answer   {answer}
    POST /sessions/<id>/tasks/<task_id>/hint
    POST /sessions/<id>/terminal-ticket          one-time ticket, 30 seconds
    WS   /terminal                    see services/lab_terminal.py
"""
from flask import Blueprint, request
from flask_jwt_extended import current_user

from app.extensions import limiter, sock
from app.schemas.lab import AnswerSchema, EmptySchema, LabQuerySchema, SessionQuerySchema
from app.security.decorators import auth_required
from app.services import lab_service, lab_terminal
from app.utils.responses import success

labs_bp = Blueprint("labs", __name__, url_prefix="/labs")


def _user_key() -> str:
    return f"user:{current_user.id}"


def _body(schema):
    return schema.load(request.get_json(silent=True) or {})


def _session(session):
    return {"session": lab_service.session_detail(session)}


@labs_bp.get("/catalog")
@auth_required
def list_labs():
    return success(lab_service.list_labs(current_user, **LabQuerySchema().load(request.args)))


@labs_bp.get("/catalog/<slug>")
@auth_required
def lab(slug):
    return success({"lab": lab_service.lab_detail(current_user, slug)})


@labs_bp.post("/catalog/<slug>/start")
@auth_required
@limiter.limit("6 per minute; 40 per hour", key_func=_user_key)
def start(slug):
    _body(EmptySchema())
    return success(_session(lab_service.start_session(current_user, slug)), "Lab started.", 201)


@labs_bp.get("/sessions")
@auth_required
def sessions():
    params = SessionQuerySchema().load(request.args)
    return success({"sessions": lab_service.my_sessions(current_user, params["lab"])})


@labs_bp.get("/sessions/<public_id>")
@auth_required
def session(public_id):
    return success(_session(lab_service.get_owned(current_user, public_id)))


@labs_bp.post("/sessions/<public_id>/stop")
@auth_required
def stop(public_id):
    return success(_session(lab_service.stop_session(current_user, public_id)), "Lab stopped.")


@labs_bp.post("/sessions/<public_id>/reset")
@auth_required
@limiter.limit("6 per minute; 40 per hour", key_func=_user_key)
def reset(public_id):
    return success(_session(lab_service.reset_session(current_user, public_id)), "Lab reset.")


@labs_bp.get("/sessions/<public_id>/network")
@auth_required
def network(public_id):
    return success({"network": lab_service.network_view(lab_service.get_owned(current_user, public_id))})


@labs_bp.post("/sessions/<public_id>/tasks/<int:task_id>/answer")
@auth_required
@limiter.limit("20 per minute; 200 per hour", key_func=_user_key)
def answer(public_id, task_id):
    result = lab_service.submit_answer(current_user, public_id, task_id, _body(AnswerSchema())["answer"])
    return success({"result": result}, result["message"])


@labs_bp.post("/sessions/<public_id>/tasks/<int:task_id>/hint")
@auth_required
def hint(public_id, task_id):
    return success(lab_service.reveal_hint(current_user, public_id, task_id), "Hint revealed.")


@labs_bp.post("/sessions/<public_id>/terminal-ticket")
@auth_required
@limiter.limit("20 per minute", key_func=_user_key)
def terminal_ticket(public_id):
    return success(lab_terminal.issue_ticket(current_user, public_id), "Terminal ticket issued.")


@sock.route("/terminal", bp=labs_bp)
def terminal(ws):
    # No JWT here: browsers cannot set headers on WebSockets. The first
    # message must be a one-time ticket (checked in serve()).
    lab_terminal.serve(ws, request.headers.get("Origin"))
