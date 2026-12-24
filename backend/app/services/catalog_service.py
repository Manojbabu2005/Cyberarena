"""
FILE: app/services/catalog_service.py

PURPOSE:
    Public, read-only catalogue: categories, published courses and published
    learning paths, with search / filter / sort / pagination.

RULES:
    * Only ``status == "published"`` and not soft-deleted content is visible.
    * Lesson *content* is never returned here — only the syllabus (titles).
    * When the caller is logged in, each course/path also carries that
      user's enrolment and progress, so the UI can show "Continue" buttons.

USED BY:
    api/catalog/routes.py
"""
from sqlalchemy import func, or_

from app.errors import ApiError
from app.extensions import db
from app.models import Category, Challenge, ContentStatus, Course, Difficulty, Lab, LearningPath, PathEnrollment, path_courses
from app.services import lms_serializers as S
from app.services.progress import course_progress_map
from app.utils.time import iso

SORTS = {
    "newest": (Course.published_at.desc(), Course.id.desc()),
    "title": (Course.title.asc(),),
    "difficulty": (Course.difficulty.asc(), Course.title.asc()),
}


def _published_courses():
    return db.select(Course).where(Course.status == ContentStatus.PUBLISHED.value, Course.deleted_at.is_(None))


def _published_paths():
    return db.select(LearningPath).where(
        LearningPath.status == ContentStatus.PUBLISHED.value, LearningPath.deleted_at.is_(None)
    )


def public_stats() -> dict:
    """Published content, counted now. Never put estimates or wishes here."""
    def count(model):
        return db.session.execute(
            db.select(func.count(model.id)).where(model.status == ContentStatus.PUBLISHED.value, model.deleted_at.is_(None))
        ).scalar_one()

    return {"courses": count(Course), "learning_paths": count(LearningPath), "labs": count(Lab), "challenges": count(Challenge)}


def list_categories() -> list[dict]:
    rows = db.session.execute(db.select(Category).order_by(Category.name)).scalars()
    return [S.category_dict(c) for c in rows]


def _paginate(query, page, per_page):
    total = db.session.execute(db.select(func.count()).select_from(query.order_by(None).subquery())).scalar_one()
    items = db.session.execute(query.offset((page - 1) * per_page).limit(per_page)).unique().scalars().all()
    return items, {"page": page, "per_page": per_page, "total": total, "pages": (total + per_page - 1) // per_page}


def _search_filter(column_title, column_summary, search):
    pattern = f"%{search.strip().lower()}%"
    return or_(func.lower(column_title).like(pattern), func.lower(column_summary).like(pattern))


def list_courses(*, search=None, category=None, difficulty=None, sort="newest", page=1, per_page=12, viewer=None) -> dict:
    query = _published_courses()
    if search:
        query = query.where(_search_filter(Course.title, Course.summary, search))
    if category:
        query = query.join(Category, Course.category_id == Category.id).where(Category.slug == category)
    if difficulty:
        query = query.where(Course.difficulty == difficulty)
    query = query.order_by(*SORTS.get(sort, SORTS["newest"]))
    courses, pagination = _paginate(query, page, per_page)
    progress = course_progress_map(viewer, courses) if viewer else {}
    items = [{**S.course_card(c), "enrollment": progress.get(c.id)} for c in courses]
    return {"items": items, "pagination": pagination}


def get_published_course(slug: str) -> Course:
    course = db.session.execute(_published_courses().where(Course.slug == slug)).unique().scalar_one_or_none()
    if course is None:
        raise ApiError(404, "not_found", "Course not found.")
    return course


def course_detail(slug: str, viewer=None) -> dict:
    course = get_published_course(slug)
    data = S.course_detail(course)
    data["enrollment"] = None
    if viewer:
        progress = course_progress_map(viewer, [course]).get(course.id)
        if progress:
            data["enrollment"] = progress
            completed = set(progress["completed_lesson_ids"])
            data["syllabus"] = S.course_syllabus(course, completed)
    data["learning_paths"] = [
        {"slug": p.slug, "title": p.title}
        for p in db.session.execute(
            _published_paths().join(path_courses, path_courses.c.path_id == LearningPath.id).where(path_courses.c.course_id == course.id)
        ).unique().scalars()
    ]
    return data


def path_courses_of(path: LearningPath, published_only=True) -> list[Course]:
    query = (
        db.select(Course)
        .join(path_courses, path_courses.c.course_id == Course.id)
        .where(path_courses.c.path_id == path.id, Course.deleted_at.is_(None))
        .order_by(path_courses.c.position, Course.id)
    )
    if published_only:
        query = query.where(Course.status == ContentStatus.PUBLISHED.value)
    return db.session.execute(query).unique().scalars().all()


def _path_progress(viewer, path, courses):
    enrolled = db.session.execute(
        db.select(PathEnrollment).filter_by(user_id=viewer.id, path_id=path.id)
    ).scalar_one_or_none()
    progress = course_progress_map(viewer, courses)
    total_lessons = sum(len(S.course_lessons(c)) for c in courses)
    done_lessons = sum(len(p["completed_lesson_ids"]) for p in progress.values())
    return {
        "enrolled": enrolled is not None,
        "enrolled_at": iso(enrolled.enrolled_at) if enrolled else None,
        "completed_courses": sum(1 for p in progress.values() if p["completed"]),
        "progress_percent": round(100 * done_lessons / total_lessons) if total_lessons else 0,
    }, progress


def list_paths(*, search=None, category=None, difficulty=None, viewer=None) -> list[dict]:
    query = _published_paths()
    if search:
        query = query.where(_search_filter(LearningPath.title, LearningPath.summary, search))
    if category:
        query = query.join(Category, LearningPath.category_id == Category.id).where(Category.slug == category)
    if difficulty:
        query = query.where(LearningPath.difficulty == difficulty)
    items = []
    for path in db.session.execute(query.order_by(LearningPath.title)).unique().scalars():
        courses = path_courses_of(path)
        card = S.path_card(path, courses)
        card["progress"] = _path_progress(viewer, path, courses)[0] if viewer else None
        items.append(card)
    return items


def path_detail(slug: str, viewer=None) -> dict:
    path = db.session.execute(_published_paths().where(LearningPath.slug == slug)).unique().scalar_one_or_none()
    if path is None:
        raise ApiError(404, "not_found", "Learning path not found.")
    courses = path_courses_of(path)
    data = S.path_card(path, courses)
    data["description"] = path.description
    progress_by_course = {}
    data["progress"] = None
    if viewer:
        data["progress"], progress_by_course = _path_progress(viewer, path, courses)
    data["courses"] = [{**S.course_card(c), "enrollment": progress_by_course.get(c.id)} for c in courses]
    return data


VALID_DIFFICULTIES = [d.value for d in Difficulty]
