"""
FILE: app/services/lab_service.py

PURPOSE:
    The student side of virtual labs: catalogue, access rules, the session
    lifecycle (start / reset / stop / expire), answers, hints and results.

SESSION STATE MACHINE:
    provisioning -> running -> stopping -> completed | stopped | expired | failed
                    running <-> resetting
    Every change goes through _transition(), a compare-and-set UPDATE. When
    two requests (or a request and the sweeper) race, exactly one wins; the
    loser changes nothing. The final status is written only after the
    containers are confirmed gone, and `active_key` is released then, so
    "session ended" really means "environment removed".

OWNERSHIP:
    get_owned() is the only way routes load a session. Another user's
    session is a 404, exactly like one that does not exist.

ANSWERS:
    * token tasks:  a flag derived with HMAC from SECRET_KEY and the session
      id. It is different for every session, so sharing it is useless, and it
      is never stored.
    * fixed tasks:  compared with a scrypt hash.

CONNECTIONS:
    labs/runtime.py, labs/templates.py, services/lab_terminal.py (closes
    terminals), services/lab_maintenance.py (sweeper), api/labs/routes.py.
"""
import hashlib
import hmac
from datetime import timedelta

from flask import current_app
from sqlalchemy import func
from sqlalchemy.orm import joinedload
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app.errors import ApiError
from app.extensions import db
from app.labs.runtime import LabRuntimeError, get_runtime
from app.labs.templates import TEMPLATES, clamp
from app.models import (
    ContentStatus,
    Enrollment,
    Lab,
    LabCategory,
    LabMachine,
    LabSession,
    LabSessionEvent,
    LabSessionStatus,
    LabTask,
    LabTaskAttempt,
    NotificationType,
    PointsTransaction,
)
from app.models.user import RoleName
from app.security.crypto import constant_time_equals
from app.services import achievement_service, audit_service, notification_service
from app.utils.time import as_utc, iso, utcnow

S = LabSessionStatus
TASK_REASON = "lab_task_solved"
DIFFICULTY_ORDER = {"beginner": 0, "intermediate": 1, "advanced": 2}
# Why a session ended -> its final status (completed wins when all tasks are solved).
END_STATUS = {
    "student_stopped": S.STOPPED,
    "admin_stopped": S.STOPPED,
    "time_limit": S.EXPIRED,
    "idle_limit": S.EXPIRED,
    "start_failed": S.FAILED,
    "reset_failed": S.FAILED,
    "machine_failed": S.FAILED,
}


# --------------------------------------------------------------------------- answers
def normalise_answer(answer: str) -> str:
    return " ".join((answer or "").split()).lower()


def hash_answer(answer: str) -> str:
    return generate_password_hash(normalise_answer(answer))


def session_token(session: LabSession, key: str) -> str:
    message = f"lab-token:{session.public_id}:{key}".encode()
    digest = hmac.new(current_app.config["SECRET_KEY"].encode(), message, hashlib.sha256).hexdigest()
    return f"CA{{{digest[:20]}}}"


def _is_correct(session: LabSession, task: LabTask, answer: str) -> bool:
    if task.token_key:
        return constant_time_equals((answer or "").strip().lower(), session_token(session, task.token_key).lower())
    return bool(task.answer_hash) and check_password_hash(task.answer_hash, normalise_answer(answer))


# --------------------------------------------------------------------------- access
def _is_admin(user) -> bool:
    return user.has_any_role(RoleName.ADMIN.value)


def can_score(user, lab: Lab) -> bool:
    return (
        user.has_any_role(RoleName.STUDENT.value)
        and not user.has_any_role(RoleName.INSTRUCTOR.value, RoleName.ADMIN.value)
        and lab.author_id != user.id
        and lab.status == ContentStatus.PUBLISHED.value
    )


def get_lab(user, slug: str) -> Lab:
    """Published labs for everyone; unpublished ones only for author and admin."""
    lab = db.session.execute(db.select(Lab).filter_by(slug=slug)).scalar_one_or_none()
    visible = lab is not None and lab.deleted_at is None and (
        lab.status == ContentStatus.PUBLISHED.value or lab.author_id == user.id or _is_admin(user)
    )
    if not visible:
        raise ApiError(404, "not_found", "Lab not found.")
    return lab


def _enrolled_course_ids(user_id: int) -> set[int]:
    return set(db.session.execute(db.select(Enrollment.course_id).where(Enrollment.user_id == user_id)).scalars())


def access(user, lab: Lab, enrolled: set[int] | None = None) -> dict:
    if lab.course_id is None or lab.author_id == user.id or _is_admin(user):
        return {"allowed": True, "reason": None}
    enrolled = _enrolled_course_ids(user.id) if enrolled is None else enrolled
    if lab.course_id in enrolled:
        return {"allowed": True, "reason": None}
    return {"allowed": False, "reason": f"Enrol in “{lab.course.title}” to use this lab."}


# --------------------------------------------------------------------------- session internals
def log_event(session: LabSession, event: str, detail: str = "") -> None:
    db.session.add(LabSessionEvent(session_id=session.id, event=event, detail=str(detail)[:255]))


def _transition(session: LabSession, from_statuses, to_status: str, **values) -> bool:
    """Compare-and-set. Returns False when someone else changed the session first."""
    result = db.session.execute(
        db.update(LabSession)
        .where(
            LabSession.id == session.id,
            LabSession.status.in_(from_statuses),
            LabSession.reset_count == session.reset_count,
        )
        .values(status=to_status, status_changed_at=utcnow(), **values)
        .execution_options(synchronize_session=False)
    )
    db.session.commit()
    db.session.refresh(session)
    return result.rowcount == 1


def is_overdue(session: LabSession, now=None) -> str | None:
    now = now or utcnow()
    if as_utc(session.expires_at) <= now:
        return "time_limit"
    idle = timedelta(minutes=current_app.config["LAB_IDLE_TIMEOUT_MINUTES"])
    if as_utc(session.last_activity_at) + idle <= now:
        return "idle_limit"
    return None


def touch(session_id: int) -> None:
    db.session.execute(
        db.update(LabSession).where(LabSession.id == session_id, LabSession.status == S.RUNNING)
        .values(last_activity_at=utcnow()).execution_options(synchronize_session=False)
    )
    db.session.commit()


def _solved_task_ids(session_id: int) -> set[int]:
    return set(
        db.session.execute(
            db.select(LabTaskAttempt.task_id).where(LabTaskAttempt.session_id == session_id, LabTaskAttempt.is_correct.is_(True))
        ).scalars()
    )


def _score(session: LabSession) -> tuple[int, int, int]:
    """(percent, solved, total) by task points."""
    solved = _solved_task_ids(session.id)
    tasks = session.lab.tasks
    total_points = sum(t.points for t in tasks)
    earned = sum(t.points for t in tasks if t.id in solved)
    return (round(100 * earned / total_points) if total_points else 0, sum(t.id in solved for t in tasks), len(tasks))


def end_session(session: LabSession, reason: str, from_statuses=(S.RUNNING,), actor_id=None) -> bool:
    """Close terminals, remove the environment, save the result."""
    if not _transition(session, from_statuses, S.STOPPING, end_reason=reason):
        return False
    return finish_stopping(session, actor_id)


def finish_stopping(session: LabSession, actor_id=None) -> bool:
    """Second half of ending; the sweeper repeats it if the runtime failed."""
    from app.services import lab_terminal

    lab_terminal.close_session_terminals(session.public_id, session.end_reason or "ended")
    try:
        get_runtime().destroy(session.public_id)
    except LabRuntimeError as exc:
        current_app.logger.error("Lab cleanup failed for session %s, will retry: %s", session.public_id, exc)
        return False
    percent, solved, total = _score(session)
    all_solved = total > 0 and solved == total
    final = S.COMPLETED if all_solved else END_STATUS.get(session.end_reason, S.STOPPED)
    if not _transition(
        session, (S.STOPPING,), final, active_key=None, ended_at=utcnow(),
        score_percent=percent, tasks_completed=solved, tasks_total=total,
    ):
        return True  # another worker finished it
    log_event(session, final, session.end_reason or "")
    audit_service.record(
        "lab.session_ended", actor_id=actor_id, target_type="lab_session", target_id=session.id,
        details={"status": final, "reason": session.end_reason, "score_percent": percent},
    )
    if final == S.COMPLETED:
        notification_service.notify(
            session.user_id, NotificationType.LAB_COMPLETED, f"Lab completed: {session.lab.title}",
            f"You solved all {total} tasks.", f"/app/labs/{session.lab.slug}/results",
        )
    elif final == S.EXPIRED:
        why = "The time limit was reached." if session.end_reason == "time_limit" else "There was no activity for a while."
        notification_service.notify(
            session.user_id, NotificationType.LAB_EXPIRED, f"Lab ended: {session.lab.title}"[:160],
            f"{why} You solved {solved} of {total} tasks. You can start it again.", f"/app/labs/{session.lab.slug}/results",
        )
    db.session.commit()
    if final == S.COMPLETED:
        achievement_service.award(session.user_id)
    return True


def _provision(session: LabSession) -> None:
    template = TEMPLATES[session.lab.template_key]
    remaining = int((as_utc(session.expires_at) - utcnow()).total_seconds())
    tokens = {key: session_token(session, key) for key in template.tokens}
    # The container's own timer is a backstop, slightly after the official end.
    machines = get_runtime().provision(session.public_id, template, clamp(session.lab), max(remaining, 1) + 60, tokens)
    session.machines = [
        LabMachine(name=m.name, role=m.role, container_id=m.container_id, ip_address=m.ip_address,
                   subnet=m.subnet, has_terminal=m.has_terminal)
        for m in machines
    ]
    db.session.commit()


# --------------------------------------------------------------------------- lifecycle
def active_session(user) -> LabSession | None:
    session = db.session.execute(db.select(LabSession).filter_by(active_key=f"user:{user.id}")).scalar_one_or_none()
    if session is not None and session.status == S.RUNNING:
        reason = is_overdue(session)
        if reason and end_session(session, reason) and session.active_key is None:
            return None
    return session


LAB_CAPACITY_LOCK = 730_001  # any fixed number that no other advisory lock uses


def start_session(user, slug: str) -> LabSession:
    lab = get_lab(user, slug)
    gate = access(user, lab)
    if not gate["allowed"]:
        raise ApiError(403, "enrollment_required", gate["reason"])
    if lab.template_key not in TEMPLATES or not lab.tasks:
        raise ApiError(409, "lab_incomplete", "This lab is not ready to run yet.")
    existing = active_session(user)
    if existing is not None:
        raise ApiError(409, "session_active", f"You already have a lab open: {existing.lab.title}. Stop it first.",
                       {"lab_slug": existing.lab.slug})

    # Counting the free places and taking one must happen one student at a time.
    # Without the lock, a class that presses Start together could exceed the
    # limit, or everybody could see everybody else and be sent away.
    if db.session.get_bind().dialect.name == "postgresql":  # released by the commit or rollback below
        db.session.execute(db.select(func.pg_advisory_xact_lock(LAB_CAPACITY_LOCK)))
    active = db.session.execute(
        db.select(func.count()).select_from(LabSession).where(LabSession.status.in_(S.ACTIVE))
    ).scalar_one()
    if active >= current_app.config["LAB_MAX_CONCURRENT_SESSIONS"]:
        db.session.rollback()
        raise ApiError(503, "labs_busy", "All lab machines are in use. Please try again in a few minutes.")

    session = LabSession(
        user_id=user.id, lab_id=lab.id, active_key=f"user:{user.id}",
        expires_at=utcnow() + timedelta(minutes=clamp(lab)["duration_minutes"]),
    )
    db.session.add(session)
    try:
        db.session.commit()
    except IntegrityError:  # two start requests at once: the database lets one through
        db.session.rollback()
        raise ApiError(409, "session_active", "You already have a lab open. Stop it first.")

    log_event(session, "requested")
    audit_service.record("lab.session_started", actor_id=user.id, target_type="lab_session", target_id=session.id,
                         details={"lab": lab.slug})
    db.session.commit()
    _provision_or_fail(session, S.PROVISIONING, "start_failed")
    log_event(session, "started")
    db.session.commit()
    return session


def _provision_or_fail(session: LabSession, status: str, reason: str) -> None:
    try:
        _provision(session)
    except LabRuntimeError as exc:
        current_app.logger.error("Lab %s for session %s: %s", reason, session.public_id, exc)
        db.session.rollback()
        end_session(session, reason, (status,))
        raise ApiError(503, "lab_unavailable", "The lab environment could not be started. Please try again later.")
    if not _transition(session, (status,), S.RUNNING, last_activity_at=utcnow()):
        # The sweeper gave up on us meanwhile; leave nothing behind.
        try:
            get_runtime().destroy(session.public_id)
        except LabRuntimeError as exc:  # the sweeper removes orphans
            current_app.logger.error("Late lab cleanup failed for %s: %s", session.public_id, exc)
        raise ApiError(503, "lab_unavailable", "The lab took too long to start. Please try again.")


def get_owned(user, public_id: str) -> LabSession:
    session = db.session.execute(db.select(LabSession).filter_by(public_id=public_id, user_id=user.id)).scalar_one_or_none()
    if session is None:
        raise ApiError(404, "not_found", "Lab session not found.")
    if session.status == S.RUNNING:
        reason = is_overdue(session)
        if reason:
            end_session(session, reason)
    return session


def get_running(user, public_id: str) -> LabSession:
    session = get_owned(user, public_id)
    if session.status != S.RUNNING:
        ended = session.status not in S.ACTIVE
        raise ApiError(409, "session_not_running", "This lab session has ended." if ended else "The lab is busy. Try again in a moment.")
    return session


def stop_session(user, public_id: str) -> LabSession:
    session = get_owned(user, public_id)
    if session.status not in S.ACTIVE:
        return session  # stopping twice is harmless
    if session.status == S.STOPPING:
        finish_stopping(session, user.id)
    elif not end_session(session, "student_stopped", actor_id=user.id) and session.status != S.STOPPING:
        raise ApiError(409, "session_not_running", "The lab is busy. Try again in a moment.")
    return session


def reset_session(user, public_id: str) -> LabSession:
    """Fresh containers, same session: time left and solved tasks are kept."""
    from app.services import lab_terminal

    session = get_running(user, public_id)
    if not _transition(session, (S.RUNNING,), S.RESETTING, reset_count=session.reset_count + 1):
        raise ApiError(409, "session_not_running", "The lab is busy. Try again in a moment.")
    lab_terminal.close_session_terminals(session.public_id, "reset")
    try:
        get_runtime().destroy(session.public_id)
    except LabRuntimeError as exc:
        current_app.logger.error("Lab reset failed for session %s: %s", session.public_id, exc)
        end_session(session, "reset_failed", (S.RESETTING,))
        raise ApiError(503, "lab_unavailable", "The lab could not be reset. Please start it again.")
    _provision_or_fail(session, S.RESETTING, "reset_failed")
    log_event(session, "reset")
    db.session.commit()
    return session


# --------------------------------------------------------------------------- tasks
def _task(session: LabSession, task_id: int) -> LabTask:
    task = next((t for t in session.lab.tasks if t.id == task_id), None)
    if task is None:
        raise ApiError(404, "not_found", "Task not found.")
    return task


def submit_answer(user, public_id: str, task_id: int, answer: str) -> dict:
    session = get_running(user, public_id)
    task = _task(session, task_id)
    if task.id in _solved_task_ids(session.id):
        return {"correct": True, "already_solved": True, "points_awarded": 0, "message": "You already solved this task."}
    correct = _is_correct(session, task, answer)
    db.session.add(LabTaskAttempt(session_id=session.id, task_id=task.id, is_correct=correct))
    session.last_activity_at = utcnow()
    if correct:
        log_event(session, "task_solved", task.title)
    db.session.commit()
    awarded = _award(user, session.lab, task) if correct else 0
    new = achievement_service.award(user.id) if correct else []
    if not correct:
        message = "Not correct yet. Check your work and try again."
    else:
        message = f"Correct! +{awarded} points." if awarded else "Correct!"
    return {"correct": correct, "already_solved": False, "points_awarded": awarded, "message": message, "new_achievements": new}


def _award(user, lab: Lab, task: LabTask) -> int:
    """Points once per task ever, however many sessions are used."""
    if not can_score(user, lab) or task.points <= 0:
        return 0
    key = {"user_id": user.id, "reason": TASK_REASON, "source_type": "lab_task", "source_id": task.id}
    if db.session.execute(db.select(PointsTransaction.id).filter_by(**key)).first():
        return 0
    db.session.add(PointsTransaction(amount=task.points, description=f"Lab task: {task.title}"[:255], **key))
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return 0
    return task.points


def reveal_hint(user, public_id: str, task_id: int) -> dict:
    session = get_running(user, public_id)
    task = _task(session, task_id)
    if not task.hint:
        raise ApiError(404, "not_found", "This task has no hint.")
    if task.id not in _hinted(session):
        log_event(session, "hint_viewed", str(task.id))
        db.session.commit()
    return {"task_id": task.id, "hint": task.hint}


def _hinted(session: LabSession) -> set[int]:
    return {
        int(d) for d in db.session.execute(
            db.select(LabSessionEvent.detail).filter_by(session_id=session.id, event="hint_viewed")
        ).scalars()
    }


# --------------------------------------------------------------------------- serialisers
def category_label(slug: str) -> str:
    return LabCategory.LABELS.get(slug, slug)


def session_summary(session: LabSession) -> dict:
    return {
        "id": session.public_id,
        "lab": {"slug": session.lab.slug, "title": session.lab.title},
        "status": session.status,
        "started_at": iso(session.started_at),
        "expires_at": iso(session.expires_at),
        "ended_at": iso(session.ended_at),
        "end_reason": session.end_reason,
        "reset_count": session.reset_count,
        "score_percent": session.score_percent,
        "tasks_completed": session.tasks_completed,
        "tasks_total": session.tasks_total,
    }


def session_detail(session: LabSession) -> dict:
    solved, hinted = _solved_task_ids(session.id), _hinted(session)
    attempts = dict(
        db.session.execute(
            db.select(LabTaskAttempt.task_id, func.count()).where(LabTaskAttempt.session_id == session.id)
            .group_by(LabTaskAttempt.task_id)
        ).all()
    )
    percent, done, total = _score(session)
    data = session_summary(session)
    if session.status in S.ACTIVE:
        data.update(score_percent=percent, tasks_completed=done, tasks_total=total)
    data.update(
        server_time=iso(utcnow()),  # the browser's clock may be wrong
        instructions=session.lab.instructions,
        idle_timeout_minutes=current_app.config["LAB_IDLE_TIMEOUT_MINUTES"],
        limits=clamp(session.lab),
        tasks=[
            {
                "id": t.id,
                "position": i + 1,
                "title": t.title,
                "instructions": t.instructions,
                "points": t.points,
                "solved": t.id in solved,
                "attempts": attempts.get(t.id, 0),
                "has_hint": bool(t.hint),
                "hint": t.hint if t.id in hinted else None,
            }
            for i, t in enumerate(session.lab.tasks)
        ],
        events=[{"event": e.event, "detail": "" if e.event == "hint_viewed" else e.detail, "at": iso(e.created_at)} for e in session.events],
    )
    return data


def network_view(session: LabSession) -> dict:
    running = session.status == S.RUNNING
    networked = any(m.subnet for m in session.machines)
    return {
        "session": session_summary(session),
        "subnet": next((m.subnet for m in session.machines if m.subnet), None),
        "networked": networked,
        "machines": [
            {
                "name": m.name,
                "role": m.role,
                "ip_address": m.ip_address,
                "has_terminal": m.has_terminal,
                "status": "running" if running else ("busy" if session.status in S.ACTIVE else "removed"),
            }
            for m in session.machines
        ],
        "links": [
            {"from": a.name, "to": b.name}
            for i, a in enumerate(session.machines) for b in session.machines[i + 1:]
            if a.subnet and a.subnet == b.subnet
        ],
        "internet_access": False,
    }


def _history(user_id: int, lab_ids=None) -> dict[int, dict]:
    """Per lab: attempts, best score, completed."""
    query = db.select(LabSession).where(LabSession.user_id == user_id, LabSession.status != S.FAILED)
    if lab_ids is not None:
        query = query.where(LabSession.lab_id.in_(lab_ids))
    out: dict[int, dict] = {}
    for s in db.session.execute(query).scalars():
        entry = out.setdefault(s.lab_id, {"attempts": 0, "best_score": None, "completed": False, "active": False})
        entry["attempts"] += 1
        entry["completed"] |= s.status == S.COMPLETED
        entry["active"] |= s.status in S.ACTIVE
        if s.score_percent is not None:
            entry["best_score"] = max(entry["best_score"] or 0, s.score_percent)
    return out


def card(user, lab: Lab, history: dict, enrolled: set[int]) -> dict:
    mine = history.get(lab.id) or {"attempts": 0, "best_score": None, "completed": False, "active": False}
    status = "in_progress" if mine["active"] else "completed" if mine["completed"] else "attempted" if mine["attempts"] else "not_started"
    return {
        "id": lab.id,
        "slug": lab.slug,
        "title": lab.title,
        "summary": lab.summary,
        "category": lab.category,
        "category_label": category_label(lab.category),
        "difficulty": lab.difficulty,
        "estimated_minutes": lab.estimated_minutes,
        "points": sum(t.points for t in lab.tasks),
        "task_count": len(lab.tasks),
        "machine_count": len(TEMPLATES[lab.template_key].machines) if lab.template_key in TEMPLATES else 0,
        "course": {"slug": lab.course.slug, "title": lab.course.title} if lab.course else None,
        "access": access(user, lab, enrolled),
        "my_status": status,
        "my_attempts": mine["attempts"],
        "my_best_score": mine["best_score"],
    }


# --------------------------------------------------------------------------- student queries
def _published():
    return db.select(Lab).where(Lab.status == ContentStatus.PUBLISHED.value, Lab.deleted_at.is_(None))


def list_labs(user, category=None, difficulty=None, status=None, search=None) -> dict:
    query = _published()
    if category:
        query = query.where(Lab.category == category)
    if difficulty:
        query = query.where(Lab.difficulty == difficulty)
    if search:
        term = f"%{search.strip().lower()}%"
        query = query.where(func.lower(Lab.title).like(term) | func.lower(Lab.summary).like(term))
    current = active_session(user)
    history, enrolled = _history(user.id), _enrolled_course_ids(user.id)
    cards = [card(user, lab, history, enrolled) for lab in db.session.execute(query).scalars()]
    if status:
        cards = [c for c in cards if c["my_status"] == status]
    cards.sort(key=lambda c: (DIFFICULTY_ORDER.get(c["difficulty"], 9), c["title"]))
    return {
        "labs": cards,
        "categories": [{"slug": k, "label": v} for k, v in LabCategory.LABELS.items()],
        "active_session": session_summary(current) if current else None,
    }


def lab_detail(user, slug: str) -> dict:
    lab = get_lab(user, slug)
    current = active_session(user)
    data = card(user, lab, _history(user.id, [lab.id]), _enrolled_course_ids(user.id))
    data.update(
        description=lab.description,
        objectives=lab.objectives,
        prerequisites=lab.prerequisites,
        instructions=lab.instructions,
        status=lab.status,
        author=lab.author.full_name if lab.author else None,
        limits=clamp(lab),
        tasks=[{"position": i + 1, "title": t.title, "points": t.points} for i, t in enumerate(lab.tasks)],
        active_session=session_summary(current) if current else None,
    )
    return data


def my_sessions(user, lab: str | None = None, limit: int = 50) -> list[dict]:
    query = db.select(LabSession).join(Lab, Lab.id == LabSession.lab_id).where(LabSession.user_id == user.id)
    if lab:
        query = query.where(Lab.slug == lab)
    query = query.options(joinedload(LabSession.lab).lazyload(Lab.tasks))  # the title is needed, the tasks are not
    rows = db.session.execute(query.order_by(LabSession.started_at.desc(), LabSession.id.desc()).limit(limit)).scalars()
    return [session_summary(s) for s in rows]


def dashboard_card(user) -> dict:
    current = active_session(user)
    history = _history(user.id)
    published = set(db.session.execute(_published().with_only_columns(Lab.id)).scalars())
    return {
        "total_labs": len(published),
        "completed": sum(1 for lab_id, h in history.items() if h["completed"] and lab_id in published),
        "active_session": session_summary(current) if current else None,
        "recent": [s for s in my_sessions(user, limit=5) if s["ended_at"]][:3],
    }
