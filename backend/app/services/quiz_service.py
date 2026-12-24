"""
FILE: app/services/quiz_service.py

PURPOSE:
    Serves quizzes to learners and grades their submissions on the server.

ANSWER SECRECY (spec 6.4 "do not expose correct answers before submission"):
    * GET quiz -> lms_serializers.student_quiz, which has no is_correct field.
    * After a submission the response says, per question, whether the learner
      was right. The correct option ids, and the explanation of a question
      the learner got wrong, are only revealed once the learner has passed or
      has no attempts left (explanations usually restate the answer), so a
      learner cannot simply read the answers from a first failed attempt.

GRADING:
    A question scores its points only if the selected option set equals the
    correct option set exactly (multiple-select needs every correct option
    and no wrong ones). Unanswered = wrong. percentage = score / max * 100.
    Passing the quiz automatically completes its lesson.
"""
from app.errors import ApiError
from app.extensions import db
from app.models import NotificationType, Quiz, QuizAttempt
from app.services import achievement_service, notification_service
from app.services import lms_serializers as S
from app.services.learning_service import _require_course_access, lock_learner, record_lesson_completion
from app.services.progress import course_of_lesson
from app.utils.time import iso


def has_passed(user_id: int, quiz_id: int) -> bool:
    return db.session.execute(
        db.select(QuizAttempt.id).filter_by(user_id=user_id, quiz_id=quiz_id, passed=True).limit(1)
    ).scalar_one_or_none() is not None


def _attempts(user_id: int, quiz_id: int) -> list[QuizAttempt]:
    return db.session.execute(
        db.select(QuizAttempt).filter_by(user_id=user_id, quiz_id=quiz_id).order_by(QuizAttempt.submitted_at.desc(), QuizAttempt.id.desc())
    ).scalars().all()


def _load(user, quiz_id: int):
    quiz = db.session.get(Quiz, quiz_id)
    if quiz is None:
        raise ApiError(404, "not_found", "Quiz not found.")
    lesson, course = course_of_lesson(quiz.lesson_id)
    enrollment = _require_course_access(user, course)
    return quiz, lesson, course, enrollment


def _summary(quiz, attempts) -> dict:
    remaining = None if quiz.max_attempts is None else max(quiz.max_attempts - len(attempts), 0)
    return {
        "attempt_count": len(attempts),
        "attempts_remaining": remaining,
        "best_percentage": max((a.percentage for a in attempts), default=None),
        "passed": any(a.passed for a in attempts),
    }


def attempt_dict(attempt: QuizAttempt) -> dict:
    return {
        "id": attempt.id,
        "score": attempt.score,
        "max_score": attempt.max_score,
        "percentage": attempt.percentage,
        "passed": attempt.passed,
        "submitted_at": iso(attempt.submitted_at),
    }


def get_quiz(user, quiz_id: int) -> dict:
    quiz, lesson, course, _ = _load(user, quiz_id)
    data = S.student_quiz(quiz)
    data["lesson"] = {"id": lesson.id, "title": lesson.title}
    data["course"] = {"slug": course.slug, "title": course.title}
    data["summary"] = _summary(quiz, _attempts(user.id, quiz.id))
    return data


def list_attempts(user, quiz_id: int) -> list[dict]:
    quiz, *_ = _load(user, quiz_id)
    return [attempt_dict(a) for a in _attempts(user.id, quiz.id)]


def _normalise_answers(quiz, raw: dict) -> dict[int, set[int]]:
    questions = {q.id: q for q in quiz.questions}
    answers: dict[int, set[int]] = {}
    errors = {}
    for key, selected in raw.items():
        try:
            qid = int(key)
        except (TypeError, ValueError):
            errors[str(key)] = ["Unknown question."]
            continue
        question = questions.get(qid)
        if question is None:
            errors[str(key)] = ["Unknown question."]
            continue
        valid_ids = {o.id for o in question.options}
        chosen = set(selected)
        if not chosen <= valid_ids:
            errors[str(key)] = ["Unknown option."]
            continue
        if question.question_type != "multiple" and len(chosen) > 1:
            errors[str(key)] = ["Choose only one option."]
            continue
        answers[qid] = chosen
    if errors:
        raise ApiError(422, "validation_error", "Validation failed.", {"answers": errors})
    return answers


def submit_attempt(user, quiz_id: int, raw_answers: dict) -> dict:
    lock_learner(user.id)
    quiz, lesson, course, enrollment = _load(user, quiz_id)
    if enrollment is None:
        raise ApiError(400, "preview_only", "Previews cannot submit quizzes. Enrol to take the quiz.")
    if not quiz.questions:
        raise ApiError(409, "quiz_empty", "This quiz has no questions yet.")
    previous = _attempts(user.id, quiz.id)
    if quiz.max_attempts is not None and len(previous) >= quiz.max_attempts:
        raise ApiError(409, "attempts_exhausted", "You have used all attempts for this quiz.")

    answers = _normalise_answers(quiz, raw_answers)
    score = max_score = 0
    results = []
    for question in quiz.questions:
        correct_ids = {o.id for o in question.options if o.is_correct}
        chosen = answers.get(question.id, set())
        is_right = chosen == correct_ids
        max_score += question.points
        score += question.points if is_right else 0
        results.append({"question_id": question.id, "selected_option_ids": sorted(chosen), "correct": is_right,
                        "explanation": question.explanation, "_correct_ids": sorted(correct_ids)})

    percentage = round(100 * score / max_score, 1) if max_score else 0.0
    passed = percentage >= quiz.pass_percentage
    attempt = QuizAttempt(
        quiz_id=quiz.id, user_id=user.id, score=score, max_score=max_score, percentage=percentage, passed=passed,
        answers={str(k): sorted(v) for k, v in answers.items()},
    )
    db.session.add(attempt)
    notification_service.notify(
        user.id, NotificationType.QUIZ_RESULT,
        f"Quiz {'passed' if passed else 'not passed'}: {quiz.title} ({percentage:g}%)",
        f"{lesson.title} · pass mark {quiz.pass_percentage}%",
        f"/app/student/learn/{course.slug}/lessons/{lesson.id}",
    )
    if passed:
        record_lesson_completion(user.id, lesson, course, enrollment)
    db.session.commit()
    new = achievement_service.award(user.id)

    attempts = [attempt, *previous]
    summary = _summary(quiz, attempts)
    reveal = summary["passed"] or summary["attempts_remaining"] == 0
    for item in results:
        correct_ids = item.pop("_correct_ids")
        item["correct_option_ids"] = correct_ids if reveal else None
        if not (reveal or item["correct"]):
            item["explanation"] = None
    return {"attempt": attempt_dict(attempt), "results": results, "summary": summary, "answers_revealed": reveal,
            "lesson_completed": passed, "new_achievements": new}
