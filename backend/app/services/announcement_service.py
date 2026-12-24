"""
FILE: app/services/announcement_service.py

PURPOSE:
    Announcements (spec Part 13): staff write them, learners read them, and
    publishing sends one in-app notification to each recipient.

RULES:
    * Admins may address everyone, students, instructors or one course.
    * Instructors may only address the learners of a course they own.
    * draft -> published -> withdrawn. A published text can be corrected, but
      its audience is fixed and nobody is notified twice.
    * Readers see only published, unexpired announcements meant for them; the
      check is made here for every request, not in the browser.
"""
from app.errors import ApiError
from app.extensions import db
from app.models import (
    Announcement,
    AnnouncementStatus,
    Audience,
    ContentStatus,
    Course,
    Enrollment,
    NotificationType,
    Role,
    RoleName,
    User,
)
from app.services import audit_service, notification_service
from app.utils.time import as_utc, iso, utcnow

LINK = "/app/student/announcements"
DRAFT, PUBLISHED, WITHDRAWN = AnnouncementStatus.DRAFT, AnnouncementStatus.PUBLISHED, AnnouncementStatus.WITHDRAWN


def _is_admin(user) -> bool:
    return user.has_any_role(RoleName.ADMIN.value)


# --------------------------------------------------------------------------- readers
def visible(user, limit: int = 50) -> list[dict]:
    audiences = [Audience.EVERYONE]
    if user.has_any_role(RoleName.STUDENT.value):
        audiences.append(Audience.STUDENTS)
    if user.has_any_role(RoleName.INSTRUCTOR.value):
        audiences.append(Audience.INSTRUCTORS)
    enrolled = db.select(Enrollment.course_id).where(Enrollment.user_id == user.id)
    rows = db.session.execute(
        db.select(Announcement).outerjoin(Course, Course.id == Announcement.course_id)
        .where(Announcement.status == PUBLISHED, db.or_(Announcement.expires_at.is_(None), Announcement.expires_at > utcnow()),
               db.or_(Announcement.audience.in_(audiences),
                      db.and_(Announcement.audience == Audience.COURSE, Announcement.course_id.in_(enrolled),
                              Course.deleted_at.is_(None), Course.status == ContentStatus.PUBLISHED.value)))
        .order_by(Announcement.published_at.desc(), Announcement.id.desc()).limit(limit)
    ).unique().scalars()
    return [{"id": a.id, "title": a.title, "body": a.body, "published_at": iso(a.published_at),
             "author": a.author.full_name if a.author else None,
             "course": {"slug": a.course.slug, "title": a.course.title} if a.course else None} for a in rows]


# --------------------------------------------------------------------------- authors
def to_dict(a: Announcement) -> dict:
    expired = a.expires_at is not None and as_utc(a.expires_at) <= utcnow()
    return {"id": a.id, "title": a.title, "body": a.body, "audience": a.audience,
            "audience_label": a.course.title if a.course else Audience.LABELS[a.audience], "course_id": a.course_id,
            "status": "expired" if expired and a.status == PUBLISHED else a.status, "author": a.author.full_name if a.author else None,
            "published_at": iso(a.published_at), "expires_at": iso(a.expires_at), "updated_at": iso(a.updated_at)}


def list_managed(user) -> dict:
    query = db.select(Announcement).outerjoin(Course, Course.id == Announcement.course_id)
    courses = db.select(Course).where(Course.deleted_at.is_(None), Course.status == ContentStatus.PUBLISHED.value)
    if not _is_admin(user):
        query = query.where(Course.instructor_id == user.id)
        courses = courses.where(Course.instructor_id == user.id)
    rows = db.session.execute(query.order_by(Announcement.created_at.desc(), Announcement.id.desc()).limit(200)).unique().scalars()
    audiences = Audience.LABELS if _is_admin(user) else {Audience.COURSE: Audience.LABELS[Audience.COURSE]}
    return {"announcements": [to_dict(a) for a in rows],
            "courses": [{"id": c.id, "title": c.title} for c in db.session.execute(courses.order_by(Course.title)).unique().scalars()],
            "audiences": [{"key": k, "label": v} for k, v in audiences.items()]}


def _managed(user, announcement_id: int) -> Announcement:
    row = db.session.execute(
        db.select(Announcement).filter_by(id=announcement_id).with_for_update(of=Announcement)).unique().scalar_one_or_none()
    if row is None or not (_is_admin(user) or (row.course is not None and row.course.instructor_id == user.id)):
        raise ApiError(404, "not_found", "Announcement not found.")
    return row


def _check_target(user, audience: str, course_id):
    if audience != Audience.COURSE:
        if not _is_admin(user):
            raise ApiError(403, "forbidden", "Instructors can only write to the learners of their own courses.")
        if course_id is not None:
            raise ApiError(422, "validation_error", "Validation failed.", {"course_id": ["Only for announcements to one course."]})
        return
    course = db.session.get(Course, course_id) if course_id else None
    if course is None or course.deleted_at is not None or not (_is_admin(user) or course.instructor_id == user.id):
        raise ApiError(422, "validation_error", "Validation failed.", {"course_id": ["Choose one of your courses."]})


def _audit(action: str, user, row: Announcement, **details):
    audit_service.record(f"announcement.{action}", actor_id=user.id, target_type="announcement", target_id=row.id,
                         details={"title": row.title, **details})


def create(user, data: dict) -> dict:
    _check_target(user, data["audience"], data.get("course_id"))
    row = Announcement(**data, author_id=user.id)
    db.session.add(row)
    db.session.flush()
    _audit("created", user, row)
    db.session.commit()
    return to_dict(row)


def update(user, announcement_id: int, data: dict) -> dict:
    row = _managed(user, announcement_id)
    if row.status == WITHDRAWN:
        raise ApiError(409, "withdrawn", "A withdrawn announcement cannot be changed.")
    audience, course_id = data.get("audience", row.audience), data.get("course_id", row.course_id)
    if (audience, course_id) != (row.audience, row.course_id):
        if row.status != DRAFT:
            raise ApiError(409, "already_published", "The audience cannot change after publishing. Withdraw it and write a new one.")
        _check_target(user, audience, course_id)
    for key, value in data.items():
        setattr(row, key, value)
    _audit("updated", user, row, fields=sorted(data))
    db.session.commit()
    return to_dict(row)


def _recipients(row: Announcement):
    query = db.select(User.id).where(User.is_active.is_(True), User.deleted_at.is_(None))
    if row.audience == Audience.COURSE:
        return query.join(Enrollment, Enrollment.user_id == User.id).where(Enrollment.course_id == row.course_id)
    role = {Audience.STUDENTS: RoleName.STUDENT.value, Audience.INSTRUCTORS: RoleName.INSTRUCTOR.value}.get(row.audience)
    return query.where(User.roles.any(Role.name == role)) if role else query


def publish(user, announcement_id: int) -> tuple[dict, int]:
    """Returns (announcement, number of notifications sent)."""
    row = _managed(user, announcement_id)
    if row.status != DRAFT:
        raise ApiError(409, "not_a_draft", "Only a draft can be published.")
    if row.expires_at is not None and as_utc(row.expires_at) <= utcnow():
        raise ApiError(422, "validation_error", "Validation failed.", {"expires_at": ["The end date is already over."]})
    if row.course is not None and (row.course.deleted_at is not None or row.course.status != ContentStatus.PUBLISHED.value):
        raise ApiError(409, "course_not_published", "Learners cannot see this course at the moment, so they would not see the announcement.")
    row.status, row.published_at = PUBLISHED, utcnow()
    type_ = NotificationType.COURSE_ANNOUNCEMENT if row.course else NotificationType.ANNOUNCEMENT
    sent = notification_service.notify_many(_recipients(row), type_, row.title, row.course.title if row.course else None, LINK, exclude_id=user.id)
    _audit("published", user, row, audience=row.audience, notified=sent)
    db.session.commit()
    return to_dict(row), sent


def withdraw(user, announcement_id: int) -> dict:
    row = _managed(user, announcement_id)
    if row.status != PUBLISHED:
        raise ApiError(409, "not_published", "Only a published announcement can be withdrawn.")
    row.status = WITHDRAWN
    _audit("withdrawn", user, row)
    db.session.commit()
    return to_dict(row)


def delete(user, announcement_id: int) -> None:
    row = _managed(user, announcement_id)
    if row.status != DRAFT:
        raise ApiError(409, "not_a_draft", "Only drafts can be deleted. Withdraw a published announcement instead.")
    _audit("deleted", user, row)
    db.session.delete(row)
    db.session.commit()
