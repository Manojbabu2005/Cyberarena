"""
FILE: app/services/certificate_service.py

PURPOSE:
    Course certificates (spec 8.3): issue on course completion, list, public
    verification by code, revoke / restore by an administrator.

KEY CONCEPTS:
    * issue_missing() works from enrollments.completed_at, which progress.py
      sets only when every lesson is done. There is no endpoint that lets
      anyone ask for a certificate.
    * One certificate per learner and course (UNIQUE). It stays valid when
      lessons are added to the course later.
    * No certificate for your own course: an instructor can edit it freely.
    * The code has 80 random bits, so it cannot be guessed or counted up.
      Whoever has the code can see the name, course and date; that is the
      purpose of verification. Nothing else is shown.
    * "Download" is the browser's "Save as PDF" of a print page. The server
      does not create PDF files (no extra dependency).
"""
import secrets

from app.errors import ApiError
from app.extensions import db
from app.models import Certificate, Course, Enrollment, NotificationType, User
from app.services import audit_service, notification_service
from app.utils.time import iso, utcnow

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # 32 characters without I, O, 0, 1


def new_code() -> str:
    raw = "".join(secrets.choice(ALPHABET) for _ in range(16))
    return "CA-" + "-".join(raw[i:i + 4] for i in range(0, 16, 4))


def issue_missing(user_id: int) -> list[Certificate]:
    """Certificates for completed courses that have none yet. The caller holds the learner lock and commits."""
    has_one = db.select(Certificate.course_id).where(Certificate.user_id == user_id, Certificate.course_id.is_not(None))
    rows = db.session.execute(
        db.select(Enrollment.completed_at, Course, User.full_name)
        .join(Course, Course.id == Enrollment.course_id).join(User, User.id == Enrollment.user_id)
        .where(Enrollment.user_id == user_id, Enrollment.completed_at.is_not(None), Course.id.not_in(has_one),
               db.or_(Course.instructor_id.is_(None), Course.instructor_id != user_id))
    ).unique().all()
    issued = []
    for completed_at, course, name in rows:
        certificate = Certificate(
            code=new_code(), user_id=user_id, course_id=course.id, learner_name=name, course_title=course.title,
            instructor_name=course.instructor.full_name if course.instructor else None, completed_at=completed_at)
        db.session.add(certificate)
        issued.append(certificate)
        notification_service.notify(user_id, NotificationType.ACHIEVEMENT, f"Certificate ready: {course.title}"[:160],
                                    "You can print it or save it as a PDF.", f"/certificates/{certificate.code}")
    return issued


def to_dict(c: Certificate) -> dict:
    return {"code": c.code, "learner_name": c.learner_name, "course_title": c.course_title, "instructor_name": c.instructor_name,
            "completed_at": iso(c.completed_at), "issued_at": iso(c.issued_at), "valid": c.revoked_at is None, "revoked_at": iso(c.revoked_at)}


def list_mine(user) -> list[dict]:
    rows = db.session.execute(db.select(Certificate).where(Certificate.user_id == user.id).order_by(Certificate.issued_at.desc(), Certificate.id.desc())).scalars()
    return [{**to_dict(c), "revoked_reason": c.revoked_reason} for c in rows]


def verify(code: str) -> dict:
    row = db.session.execute(db.select(Certificate).filter_by(code=code.strip().upper())).scalar_one_or_none()
    if row is None:
        raise ApiError(404, "not_found", "No certificate has this code.")
    return to_dict(row)


# --------------------------------------------------------------------------- administration
def _admin_dict(c: Certificate) -> dict:
    return {**to_dict(c), "id": c.id, "revoked_reason": c.revoked_reason}


def list_admin(search=None, page=1, per_page=20) -> dict:
    query = db.select(Certificate)
    if search and search.strip():
        term = search.strip().lower()
        query = query.where(db.or_(*[db.func.lower(column).contains(term, autoescape=True)
                                     for column in (Certificate.learner_name, Certificate.course_title, Certificate.code)]))
    total = db.session.execute(db.select(db.func.count()).select_from(query.subquery())).scalar_one()
    rows = db.session.execute(query.order_by(Certificate.issued_at.desc(), Certificate.id.desc()).limit(per_page).offset((page - 1) * per_page)).scalars()
    return {"items": [_admin_dict(c) for c in rows],
            "pagination": {"page": page, "per_page": per_page, "total": total, "pages": max(1, -(-total // per_page))}}


def set_revoked(admin, certificate_id: int, revoked: bool, reason: str = "") -> dict:
    row = db.session.execute(db.select(Certificate).filter_by(id=certificate_id).with_for_update()).scalar_one_or_none()
    if row is None:
        raise ApiError(404, "not_found", "Certificate not found.")
    if revoked == (row.revoked_at is not None):
        raise ApiError(409, "no_change", "This certificate is already " + ("revoked." if revoked else "valid."))
    row.revoked_at = utcnow() if revoked else None
    row.revoked_reason = reason.strip() if revoked else None
    audit_service.record("certificate.revoked" if revoked else "certificate.restored", actor_id=admin.id, target_type="certificate",
                         target_id=row.id, details={"code": row.code, "reason": reason.strip()})
    notification_service.notify(row.user_id, NotificationType.ACCOUNT, f"Certificate {'revoked' if revoked else 'restored'}: {row.course_title}"[:160],
                                reason.strip() or None, "/app/student/achievements")
    db.session.commit()
    return _admin_dict(row)
