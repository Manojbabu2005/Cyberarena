"""
FILE: app/services/lab_authoring_service.py

PURPOSE:
    Lab management for instructors and admins (page 28): definitions, tasks,
    resource limits, the review workflow (same as courses and challenges),
    usage figures, and the admin's view of running sessions.

PERMISSIONS (enforced here, not only in the UI):
    * Instructors manage only labs they authored (others -> 404) and edit
      only draft / rejected ones. Admins manage everything.
    * Authors pick a template from the allow-list (labs/templates.py). They
      cannot supply an image, a command or limits above the platform maximum.
    * Fixed answers are write-only: hashed on input, never returned.

CONNECTIONS:
    models/lab.py, api/manage/lab_routes.py, lab_service.py.
"""
from sqlalchemy import func
from sqlalchemy.orm import joinedload

from app.errors import ApiError
from app.extensions import db
from app.labs import templates as T
from app.models import (
    ContentApproval,
    ContentStatus,
    Course,
    Lab,
    LabSession,
    LabSessionStatus,
    LabTask,
    NotificationType,
    User,
)
from app.models.user import RoleName
from app.services import audit_service, lab_service, notification_service
from app.services.authoring_service import _unique_slug
from app.utils.time import iso, utcnow

EDITABLE_BY_INSTRUCTOR = {ContentStatus.DRAFT.value, ContentStatus.REJECTED.value}
FIELDS = ("title", "summary", "description", "objectives", "prerequisites", "instructions", "category", "difficulty",
          "estimated_minutes", "template_key", "duration_minutes", "cpu_millis", "memory_mb", "course_id")


def _is_admin(user) -> bool:
    return user.has_any_role(RoleName.ADMIN.value)


def get_managed(user, lab_id: int) -> Lab:
    lab = db.session.get(Lab, lab_id)
    if lab is None or lab.deleted_at is not None or (not _is_admin(user) and lab.author_id != user.id):
        raise ApiError(404, "not_found", "Lab not found.")
    return lab


def get_editable(user, lab_id: int) -> Lab:
    lab = get_managed(user, lab_id)
    if not _is_admin(user) and lab.status not in EDITABLE_BY_INSTRUCTOR:
        raise ApiError(409, "content_locked", "This lab is submitted or published and can no longer be edited by instructors.")
    return lab


def _slug(title: str, exclude_id=None) -> str:
    """/app/labs/current and /app/labs/results are pages of the SPA."""
    slug = _unique_slug(Lab, title, exclude_id=exclude_id)
    return _unique_slug(Lab, f"{title} lab", exclude_id=exclude_id) if slug in {"current", "results"} else slug


def _invalid(field: str, message: str) -> ApiError:
    return ApiError(422, "validation_error", "Validation failed.", {field: [message]})


# --------------------------------------------------------------------------- serialisers
def options(user) -> dict:
    """Everything the editor form may offer."""
    courses = db.select(Course).where(Course.deleted_at.is_(None)).order_by(Course.title)
    if not _is_admin(user):
        courses = courses.where(Course.instructor_id == user.id)
    return {
        "templates": [
            {"key": t.key, "label": t.label, "machines": [m.name for m in t.machines], "networked": t.networked, "tokens": list(t.tokens)}
            for t in T.TEMPLATES.values()
        ],
        "categories": [{"slug": k, "label": v} for k, v in lab_service.LabCategory.LABELS.items()],
        "courses": [{"id": c.id, "title": c.title} for c in db.session.execute(courses).unique().scalars()],
        "maximums": {"duration_minutes": T.MAX_DURATION_MINUTES, "cpu_millis": T.MAX_CPU_MILLIS,
                     "memory_mb": T.MAX_MEMORY_MB, "min_memory_mb": T.MIN_MEMORY_MB},
    }


def _usage(lab_ids: list[int]) -> dict[int, dict]:
    if not lab_ids:
        return {}
    completed = func.sum(db.case((LabSession.status == LabSessionStatus.COMPLETED, 1), else_=0))
    rows = db.session.execute(
        db.select(LabSession.lab_id, func.count(), func.count(func.distinct(LabSession.user_id)), completed, func.avg(LabSession.score_percent))
        .where(LabSession.lab_id.in_(lab_ids), LabSession.status != LabSessionStatus.FAILED).group_by(LabSession.lab_id)
    ).all()
    return {
        lab_id: {"sessions": n, "learners": users, "completed": int(done or 0), "average_score": round(float(avg), 1) if avg is not None else None}
        for lab_id, n, users, done, avg in rows
    }


def manage_card(lab: Lab, usage=None) -> dict:
    return {
        "id": lab.id,
        "slug": lab.slug,
        "title": lab.title,
        "summary": lab.summary,
        "category": lab.category,
        "category_label": lab_service.category_label(lab.category),
        "difficulty": lab.difficulty,
        "template_key": lab.template_key,
        "status": lab.status,
        "task_count": len(lab.tasks),
        "author": {"id": lab.author_id, "name": lab.author.full_name if lab.author else None},
        "updated_at": iso(lab.updated_at),
        "published_at": iso(lab.published_at),
        "usage": usage or {"sessions": 0, "learners": 0, "completed": 0, "average_score": None},
    }


def manage_detail(lab: Lab) -> dict:
    data = manage_card(lab, _usage([lab.id]).get(lab.id))
    data.update({k: getattr(lab, k) for k in FIELDS})
    approvals = db.session.execute(
        db.select(ContentApproval, User.full_name).outerjoin(User, User.id == ContentApproval.actor_id)
        .where(ContentApproval.content_type == "lab", ContentApproval.content_id == lab.id)
        .order_by(ContentApproval.created_at.desc(), ContentApproval.id.desc())
    ).all()
    data.update(
        tasks=[
            {"id": t.id, "position": i + 1, "title": t.title, "instructions": t.instructions, "hint": t.hint,
             "points": t.points, "token_key": t.token_key, "has_answer": bool(t.answer_hash)}
            for i, t in enumerate(lab.tasks)
        ],
        approvals=[{"action": a.action, "actor": name, "note": a.note, "created_at": iso(a.created_at)} for a, name in approvals],
    )
    return data


# --------------------------------------------------------------------------- definitions
def all_cards(author_id=None, status=None) -> list[dict]:
    query = db.select(Lab).options(joinedload(Lab.author)).where(Lab.deleted_at.is_(None))
    if author_id is not None:
        query = query.where(Lab.author_id == author_id)
    if status:
        query = query.where(Lab.status == status)
    labs = list(db.session.execute(query.order_by(Lab.updated_at.desc())).scalars())
    usage = _usage([lab.id for lab in labs])
    return [manage_card(lab, usage.get(lab.id)) for lab in labs]


def list_managed(user, status=None) -> list[dict]:
    return all_cards(None if _is_admin(user) else user.id, status)


def _check_course(user, course_id) -> None:
    if course_id is None:
        return
    course = db.session.get(Course, course_id)
    if course is None or course.deleted_at is not None or (not _is_admin(user) and course.instructor_id != user.id):
        raise _invalid("course_id", "Choose one of your own courses.")


def _apply_tasks(lab: Lab, items: list[dict]) -> None:
    """The list replaces the lab's tasks. Known ids are updated in place, so
    students' attempts and points stay attached to the same task."""
    existing = {t.id: t for t in lab.tasks}
    result = []
    for position, item in enumerate(items):
        task = LabTask()
        if item.get("id") is not None:
            task = existing.pop(item["id"], None)
            if task is None:
                raise _invalid("tasks", "A task in the list does not belong to this lab.")
        task.position = position
        for key in ("title", "instructions", "hint", "points"):
            setattr(task, key, item[key])
        answer, token = (item.get("answer") or "").strip(), item.get("token_key") or None
        if answer and token:
            raise _invalid("tasks", f"“{task.title}”: use a fixed answer or a session flag, not both.")
        if token:
            task.token_key, task.answer_hash = token, None
        elif answer:
            task.answer_hash, task.token_key = lab_service.hash_answer(answer), None
        elif not task.answer_hash:
            raise _invalid("tasks", f"“{task.title}” needs an answer or a session flag.")
        result.append(task)
    lab.tasks = result


def _check_tokens(lab: Lab) -> None:
    allowed = T.TEMPLATES[lab.template_key].tokens
    for task in lab.tasks:
        if task.token_key and task.token_key not in allowed:
            raise _invalid("tasks", f"“{task.title}”: the chosen environment has no session flag “{task.token_key}”.")


def create(user, data: dict) -> Lab:
    _check_course(user, data.get("course_id"))
    lab = Lab(slug=_slug(data["title"]), author_id=user.id, status=ContentStatus.DRAFT.value,
              **{k: data[k] for k in FIELDS if k in data})
    _apply_tasks(lab, data["tasks"])
    _check_tokens(lab)
    db.session.add(lab)
    db.session.flush()
    audit_service.record("lab.created", actor_id=user.id, target_type="lab", target_id=lab.id)
    db.session.commit()
    return lab


def update(user, lab_id: int, data: dict) -> Lab:
    lab = get_editable(user, lab_id)
    if data.get("course_id") != lab.course_id and "course_id" in data:
        _check_course(user, data["course_id"])
    try:
        with db.session.no_autoflush:
            if "title" in data and data["title"] != lab.title and lab.status != ContentStatus.PUBLISHED.value:
                lab.slug = _slug(data["title"], exclude_id=lab.id)
            for key in FIELDS:
                if key in data:
                    setattr(lab, key, data[key])
            if "tasks" in data:
                _apply_tasks(lab, data["tasks"])
            _check_tokens(lab)
            if lab.status == ContentStatus.PUBLISHED.value and not lab.tasks:
                raise _invalid("tasks", "A published lab needs at least one task.")
    except ApiError:
        db.session.rollback()
        raise
    lab.updated_at = utcnow()
    audit_service.record("lab.updated", actor_id=user.id, target_type="lab", target_id=lab.id, details={"fields": sorted(data)})
    db.session.commit()
    return lab


def archive(user, lab_id: int) -> None:
    lab = get_managed(user, lab_id)
    if not _is_admin(user) and lab.status not in EDITABLE_BY_INSTRUCTOR:
        raise ApiError(409, "content_locked", "Ask an administrator to archive a submitted or published lab.")
    lab.status = ContentStatus.ARCHIVED.value
    lab.deleted_at = utcnow()
    audit_service.record("lab.archived", actor_id=user.id, target_type="lab", target_id=lab.id)
    db.session.commit()


# --------------------------------------------------------------------------- review workflow
def _approval(lab: Lab, action: str, actor, note: str) -> None:
    db.session.add(ContentApproval(content_type="lab", content_id=lab.id, action=action, actor_id=actor.id, note=note))
    audit_service.record(f"lab.{action}", actor_id=actor.id, target_type="lab", target_id=lab.id)


def _ready(lab: Lab) -> None:
    missing = [label for ok, label in (
        ((lab.description or "").strip(), "a description"), ((lab.instructions or "").strip(), "instructions"), (lab.tasks, "at least one task"),
    ) if not ok]
    if missing:
        raise ApiError(409, "lab_incomplete", f"Add {' and '.join(missing)} first.")


def _tell_author(lab: Lab, admin, title: str, note: str) -> None:
    if lab.author_id and lab.author_id != admin.id:
        notification_service.notify(lab.author_id, NotificationType.CONTENT_REVIEW, title, note or None, "/app/instructor/labs")


def submit(user, lab_id: int, note: str = "") -> Lab:
    lab = get_managed(user, lab_id)
    if lab.status not in EDITABLE_BY_INSTRUCTOR:
        raise ApiError(409, "invalid_status", f"A {lab.status} lab cannot be submitted.")
    _ready(lab)
    lab.status = ContentStatus.PENDING_REVIEW.value
    _approval(lab, "submitted", user, note)
    notification_service.notify_admins(
        NotificationType.CONTENT_REVIEW, f"Lab submitted for review: {lab.title}",
        f"Submitted by {user.full_name}." + (f" Note: {note}" if note else ""), "/app/admin/labs", exclude_id=user.id,
    )
    db.session.commit()
    return lab


def review(admin, lab_id: int, decision: str, note: str = "") -> Lab:
    lab = get_managed(admin, lab_id)
    if lab.status not in {ContentStatus.PENDING_REVIEW.value, *EDITABLE_BY_INSTRUCTOR}:
        raise ApiError(409, "invalid_status", f"A {lab.status} lab cannot be reviewed.")
    if decision == "approve":
        _ready(lab)
        lab.status = ContentStatus.PUBLISHED.value
        lab.published_at = lab.published_at or utcnow()
        _approval(lab, "approved", admin, note)
        _tell_author(lab, admin, f"Lab approved and published: {lab.title}", note)
    else:
        if not note.strip():
            raise _invalid("note", "Explain why the lab was rejected.")
        lab.status = ContentStatus.REJECTED.value
        _approval(lab, "rejected", admin, note)
        _tell_author(lab, admin, f"Lab needs changes: {lab.title}", note)
    db.session.commit()
    return lab


def unpublish(admin, lab_id: int, note: str = "") -> Lab:
    lab = get_managed(admin, lab_id)
    if lab.status != ContentStatus.PUBLISHED.value:
        raise ApiError(409, "invalid_status", "Only published labs can be unpublished.")
    lab.status = ContentStatus.DRAFT.value
    _approval(lab, "unpublished", admin, note)
    _tell_author(lab, admin, f"Lab unpublished: {lab.title}", note)
    db.session.commit()
    return lab


# --------------------------------------------------------------------------- usage
def _with_user(session: LabSession) -> dict:
    return {**lab_service.session_summary(session), "user": session.user.full_name}


def lab_sessions(user, lab_id: int, limit: int = 50) -> list[dict]:
    lab = get_managed(user, lab_id)
    rows = db.session.execute(
        db.select(LabSession).options(joinedload(LabSession.user)).where(LabSession.lab_id == lab.id).order_by(LabSession.started_at.desc(), LabSession.id.desc()).limit(limit)
    ).scalars()
    return [_with_user(s) for s in rows]


def active_sessions() -> list[dict]:
    rows = db.session.execute(
        db.select(LabSession).options(joinedload(LabSession.user), joinedload(LabSession.lab).lazyload(Lab.tasks))
        .where(LabSession.status.in_(LabSessionStatus.ACTIVE)).order_by(LabSession.started_at)
    ).scalars()
    return [_with_user(s) for s in rows]


def admin_stop(admin, public_id: str) -> dict:
    session = db.session.execute(db.select(LabSession).filter_by(public_id=public_id)).scalar_one_or_none()
    if session is None:
        raise ApiError(404, "not_found", "Lab session not found.")
    if session.status == LabSessionStatus.RUNNING:
        lab_service.end_session(session, "admin_stopped", actor_id=admin.id)
    elif session.status in LabSessionStatus.ACTIVE:
        raise ApiError(409, "session_not_running", "The lab is busy. Try again in a moment.")
    return _with_user(session)
