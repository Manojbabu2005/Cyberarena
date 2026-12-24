"""
FILE: app/models/learning.py

PURPOSE:
    The learning-management (LMS) data model:

        categories
        learning_paths ──< path_courses >── courses ──< modules ──< lessons
                                                │                   ├──< lesson_resources
                                                │                   └── quizzes ──< questions ──< quiz_options
        users ──< enrollments >── courses        users ──< lesson_progress >── lessons
        users ──< path_enrollments >── learning_paths
        users ──< quiz_attempts >── quizzes
        content_approvals (review history for courses / paths)

WHY THESE SHAPES:
    * ``position`` columns give instructors an explicit order for modules,
      lessons, questions and options (never rely on id order).
    * ``status`` (draft -> pending_review -> published, or rejected / archived)
      drives the instructor-submits / admin-approves workflow.
    * Quiz answers live in ``quiz_options.is_correct``. Serialisers for
      students never include that column — see services/learning_service.py.
    * ``enrollments`` stores the student's place (last_lesson_id) so they can
      resume, plus completed_at once every lesson is complete.

USED BY:
    services/catalog_service.py, learning_service.py, quiz_service.py,
    authoring_service.py, cli.py (seed-sample-content), tests.

BEFORE MODIFYING:
    Generate a migration (flask --app run db migrate -m "...") and review it.
"""
import enum

from sqlalchemy import JSON, Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Table, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.utils.time import utcnow


class ContentStatus(str, enum.Enum):
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    PUBLISHED = "published"
    REJECTED = "rejected"
    ARCHIVED = "archived"


class Difficulty(str, enum.Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class QuestionType(str, enum.Enum):
    SINGLE = "single"          # exactly one correct option
    MULTIPLE = "multiple"      # one or more correct options, all must be chosen
    TRUE_FALSE = "true_false"  # two options: True / False


def _timestamps():
    return (
        mapped_column(DateTime(timezone=True), nullable=False, default=utcnow),
        mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow),
    )


class Category(db.Model):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


path_courses = Table(
    "path_courses",
    db.metadata,
    Column("path_id", Integer, ForeignKey("learning_paths.id", ondelete="CASCADE"), primary_key=True),
    Column("course_id", Integer, ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True),
    Column("position", Integer, nullable=False, default=0),
)


class LearningPath(db.Model):
    __tablename__ = "learning_paths"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    summary: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False, default=Difficulty.BEGINNER.value)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id", ondelete="SET NULL"))
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=ContentStatus.DRAFT.value, index=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    published_at = mapped_column(DateTime(timezone=True))
    deleted_at = mapped_column(DateTime(timezone=True))
    created_at, updated_at = _timestamps()

    category = relationship("Category", lazy="joined")


class Course(db.Model):
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    summary: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    prerequisites: Mapped[str] = mapped_column(Text, nullable=False, default="")
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False, default=Difficulty.BEGINNER.value, index=True)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id", ondelete="SET NULL"), index=True)
    instructor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    estimated_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cover_image_url: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=ContentStatus.DRAFT.value, index=True)
    published_at = mapped_column(DateTime(timezone=True))
    deleted_at = mapped_column(DateTime(timezone=True))
    created_at, updated_at = _timestamps()

    category = relationship("Category", lazy="joined")
    instructor = relationship("User", lazy="joined")
    modules: Mapped[list["Module"]] = relationship(
        back_populates="course", order_by="Module.position", cascade="all, delete-orphan", lazy="selectin"
    )


class Module(db.Model):
    __tablename__ = "modules"

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at, updated_at = _timestamps()

    course: Mapped[Course] = relationship(back_populates="modules")
    lessons: Mapped[list["Lesson"]] = relationship(
        back_populates="module", order_by="Lesson.position", cascade="all, delete-orphan", lazy="selectin"
    )


class Lesson(db.Model):
    __tablename__ = "lessons"

    id: Mapped[int] = mapped_column(primary_key=True)
    module_id: Mapped[int] = mapped_column(ForeignKey("modules.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    # Markdown, up to a whole page. deferred = read from the database only when
    # used, because course lists touch every lesson but never show the text.
    content: Mapped[str] = mapped_column(Text, nullable=False, default="", deferred=True)
    video_url: Mapped[str | None] = mapped_column(String(500))
    estimated_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at, updated_at = _timestamps()

    module: Mapped[Module] = relationship(back_populates="lessons")
    resources: Mapped[list["LessonResource"]] = relationship(
        back_populates="lesson", order_by="LessonResource.position", cascade="all, delete-orphan"
    )
    quiz: Mapped["Quiz | None"] = relationship(
        back_populates="lesson", uselist=False, cascade="all, delete-orphan", lazy="selectin"
    )


class LessonResource(db.Model):
    __tablename__ = "lesson_resources"

    id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(20), nullable=False, default="link")  # link | download | image
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    lesson: Mapped[Lesson] = relationship(back_populates="resources")


class Quiz(db.Model):
    __tablename__ = "quizzes"

    id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    pass_percentage: Mapped[int] = mapped_column(Integer, nullable=False, default=70)
    max_attempts: Mapped[int | None] = mapped_column(Integer)  # None = unlimited
    created_at, updated_at = _timestamps()

    lesson: Mapped[Lesson] = relationship(back_populates="quiz")
    questions: Mapped[list["Question"]] = relationship(
        back_populates="quiz", order_by="Question.position", cascade="all, delete-orphan"
    )


class Question(db.Model):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(primary_key=True)
    quiz_id: Mapped[int] = mapped_column(ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False, index=True)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[str] = mapped_column(String(20), nullable=False, default=QuestionType.SINGLE.value)
    explanation: Mapped[str] = mapped_column(Text, nullable=False, default="")
    points: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    quiz: Mapped[Quiz] = relationship(back_populates="questions")
    options: Mapped[list["QuizOption"]] = relationship(
        back_populates="question", order_by="QuizOption.position", cascade="all, delete-orphan", lazy="selectin"
    )


class QuizOption(db.Model):
    __tablename__ = "quiz_options"

    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True)
    text: Mapped[str] = mapped_column(String(500), nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    question: Mapped[Question] = relationship(back_populates="options")


class QuizAttempt(db.Model):
    __tablename__ = "quiz_attempts"

    id: Mapped[int] = mapped_column(primary_key=True)
    quiz_id: Mapped[int] = mapped_column(ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    max_score: Mapped[int] = mapped_column(Integer, nullable=False)
    percentage: Mapped[float] = mapped_column(Float, nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    answers = mapped_column(JSON, nullable=False, default=dict)  # {question_id: [option_id, ...]}
    submitted_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class Enrollment(db.Model):
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("user_id", "course_id", name="uq_enrollment_user_course"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True)
    enrolled_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    last_lesson_id: Mapped[int | None] = mapped_column(ForeignKey("lessons.id", ondelete="SET NULL"))
    last_activity_at = mapped_column(DateTime(timezone=True))
    completed_at = mapped_column(DateTime(timezone=True))

    course = relationship("Course", lazy="joined")


class PathEnrollment(db.Model):
    __tablename__ = "path_enrollments"
    __table_args__ = (UniqueConstraint("user_id", "path_id", name="uq_path_enrollment_user_path"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    path_id: Mapped[int] = mapped_column(ForeignKey("learning_paths.id", ondelete="CASCADE"), nullable=False, index=True)
    enrolled_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    path = relationship("LearningPath", lazy="joined")


class LessonProgress(db.Model):
    __tablename__ = "lesson_progress"
    __table_args__ = (UniqueConstraint("user_id", "lesson_id", name="uq_lesson_progress_user_lesson"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False, index=True)
    completed_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class ContentApproval(db.Model):
    """One row per submit / review event, giving a full approval history."""

    __tablename__ = "content_approvals"

    id: Mapped[int] = mapped_column(primary_key=True)
    content_type: Mapped[str] = mapped_column(String(32), nullable=False)  # course | learning_path | challenge | lab
    content_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(20), nullable=False)  # submitted | approved | rejected | unpublished
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
