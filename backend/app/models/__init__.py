"""
FILE: app/models/__init__.py

PURPOSE:
    Imports every model so SQLAlchemy's metadata (and therefore Alembic's
    autogenerate and ``db.create_all`` in tests) knows about every table.
    Add each new model module here.
"""
from app.models.audit_log import AuditLog
from app.models.learning import (
    Category,
    ContentApproval,
    ContentStatus,
    Course,
    Difficulty,
    Enrollment,
    LearningPath,
    Lesson,
    LessonProgress,
    LessonResource,
    Module,
    PathEnrollment,
    Question,
    QuestionType,
    Quiz,
    QuizAttempt,
    QuizOption,
    path_courses,
)
from app.models.contact import ContactMessage, ContactStatus, ContactSubject
from app.models.ctf import (
    Challenge,
    ChallengeHint,
    ChallengeSubmission,
    CtfCategory,
    HintUnlock,
    PointsTransaction,
)
from app.models.gamification import (
    Achievement,
    Announcement,
    AnnouncementStatus,
    Audience,
    BadgeCategory,
    Certificate,
    Metric,
    UserAchievement,
)
from app.models.lab import (
    Lab,
    LabCategory,
    LabMachine,
    LabSession,
    LabSessionEvent,
    LabSessionStatus,
    LabTask,
    LabTaskAttempt,
    LabTerminalTicket,
)
from app.models.notification import Notification, NotificationType
from app.models.tokens import EmailVerificationToken, PasswordResetToken, RefreshToken
from app.models.user import Profile, Role, RoleName, User, user_roles

__all__ = [
    "Category", "ContentApproval", "ContentStatus", "Course", "Difficulty", "Enrollment",
    "LearningPath", "Lesson", "LessonProgress", "LessonResource", "Module", "PathEnrollment",
    "Question", "QuestionType", "Quiz", "QuizAttempt", "QuizOption", "path_courses",
    "AuditLog",
    "ContactMessage", "ContactStatus", "ContactSubject",
    "Challenge", "ChallengeHint", "ChallengeSubmission", "CtfCategory", "HintUnlock", "PointsTransaction",
    "Lab", "LabCategory", "LabMachine", "LabSession", "LabSessionEvent", "LabSessionStatus",
    "LabTask", "LabTaskAttempt", "LabTerminalTicket",
    "Achievement", "Announcement", "AnnouncementStatus", "Audience", "BadgeCategory", "Certificate", "Metric", "UserAchievement",
    "Notification",
    "NotificationType",
    "EmailVerificationToken",
    "PasswordResetToken",
    "Profile",
    "RefreshToken",
    "Role",
    "RoleName",
    "User",
    "user_roles",
]
