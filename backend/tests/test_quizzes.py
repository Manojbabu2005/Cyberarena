"""Quiz secrecy, grading, attempts and lesson completion."""
from app.extensions import db
from tests.conftest import bearer, get_course, login, make_user

LINUX = "linux-command-line-fundamentals"


def _quiz_lesson():
    lessons = [l for m in get_course(LINUX).modules for l in m.lessons]
    return lessons[1]  # "Navigating the filesystem" (3 questions)


def _correct_answers(quiz):
    return {str(q.id): [o.id for o in q.options if o.is_correct] for q in quiz.questions}


def _wrong_answers(quiz):
    return {str(q.id): [next(o.id for o in q.options if not o.is_correct)] for q in quiz.questions}


def _enrolled(client):
    make_user()
    token = login(client)
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token))
    return token


def test_quiz_never_exposes_answers_before_submission(client, seeded):
    token = _enrolled(client)
    quiz = _quiz_lesson().quiz
    response = client.get(f"/api/v1/learning/quizzes/{quiz.id}", headers=bearer(token))
    assert response.status_code == 200
    raw = response.get_data(as_text=True)
    assert "is_correct" not in raw and "explanation" not in raw
    assert response.get_json()["data"]["quiz"]["summary"]["attempt_count"] == 0


def test_quiz_requires_enrollment(client, seeded):
    make_user()
    token = login(client)
    assert client.get(f"/api/v1/learning/quizzes/{_quiz_lesson().quiz.id}", headers=bearer(token)).status_code == 403


def test_failed_attempt_hides_correct_options(client, seeded):
    token = _enrolled(client)
    quiz = _quiz_lesson().quiz
    response = client.post(f"/api/v1/learning/quizzes/{quiz.id}/attempts", json={"answers": _wrong_answers(quiz)}, headers=bearer(token))
    assert response.status_code == 201
    data = response.get_json()["data"]
    assert data["attempt"]["passed"] is False and data["attempt"]["score"] == 0
    assert data["answers_revealed"] is False
    assert all(r["correct_option_ids"] is None for r in data["results"])
    # Explanations of wrong answers restate the answer, so they are hidden too
    assert all(r["explanation"] is None for r in data["results"])
    assert data["lesson_completed"] is False


def test_passing_reveals_answers_and_completes_lesson(client, seeded):
    token = _enrolled(client)
    lesson = _quiz_lesson()
    quiz = lesson.quiz
    data = client.post(f"/api/v1/learning/quizzes/{quiz.id}/attempts", json={"answers": _correct_answers(quiz)}, headers=bearer(token)).get_json()["data"]
    assert data["attempt"]["percentage"] == 100.0 and data["attempt"]["passed"] is True
    assert data["answers_revealed"] is True and data["lesson_completed"] is True
    lesson_body = client.get(f"/api/v1/learning/lessons/{lesson.id}", headers=bearer(token)).get_json()["data"]["lesson"]
    assert lesson_body["completed"] is True


def test_multiple_select_needs_exact_set(client, seeded):
    token = _enrolled(client)
    quiz = _quiz_lesson().quiz
    answers = _correct_answers(quiz)
    multi = next(q for q in quiz.questions if q.question_type == "multiple")
    answers[str(multi.id)] = answers[str(multi.id)][:1]  # only one of the correct options
    data = client.post(f"/api/v1/learning/quizzes/{quiz.id}/attempts", json={"answers": answers}, headers=bearer(token)).get_json()["data"]
    result = next(r for r in data["results"] if r["question_id"] == multi.id)
    assert result["correct"] is False
    assert data["attempt"]["score"] == data["attempt"]["max_score"] - 1


def test_invalid_answers_rejected(client, seeded):
    token = _enrolled(client)
    quiz = _quiz_lesson().quiz
    single = next(q for q in quiz.questions if q.question_type == "single")
    other_quiz_option = get_course("networking-essentials-tcp-ip").modules[0].lessons[1].quiz.questions[0].options[0].id
    for answers in ({str(single.id): [o.id for o in single.options[:2]]}, {str(single.id): [other_quiz_option]}, {"999999": [1]}):
        response = client.post(f"/api/v1/learning/quizzes/{quiz.id}/attempts", json={"answers": answers}, headers=bearer(token))
        assert response.status_code == 422, answers


def test_max_attempts_enforced_and_answers_revealed_when_exhausted(client, seeded):
    token = _enrolled(client)
    quiz = _quiz_lesson().quiz
    quiz.max_attempts = 2
    db.session.commit()
    url = f"/api/v1/learning/quizzes/{quiz.id}/attempts"
    first = client.post(url, json={"answers": _wrong_answers(quiz)}, headers=bearer(token)).get_json()["data"]
    assert first["summary"]["attempts_remaining"] == 1 and first["answers_revealed"] is False
    second = client.post(url, json={"answers": _wrong_answers(quiz)}, headers=bearer(token)).get_json()["data"]
    assert second["summary"]["attempts_remaining"] == 0 and second["answers_revealed"] is True
    assert all(r["explanation"] and r["correct_option_ids"] for r in second["results"])
    third = client.post(url, json={"answers": _correct_answers(quiz)}, headers=bearer(token))
    assert third.status_code == 409 and third.get_json()["error"]["code"] == "attempts_exhausted"
    history = client.get(url, headers=bearer(token)).get_json()["data"]["attempts"]
    assert len(history) == 2


def test_course_completes_when_all_lessons_done(client, seeded):
    token = _enrolled(client)
    course = get_course(LINUX)
    for lesson in [l for m in course.modules for l in m.lessons]:
        if lesson.quiz:
            client.post(f"/api/v1/learning/quizzes/{lesson.quiz.id}/attempts", json={"answers": _correct_answers(lesson.quiz)}, headers=bearer(token))
        else:
            client.post(f"/api/v1/learning/lessons/{lesson.id}/complete", headers=bearer(token))
    enrollment = client.get("/api/v1/learning/enrollments", headers=bearer(token)).get_json()["data"]["courses"][0]["enrollment"]
    assert enrollment["completed"] is True and enrollment["progress_percent"] == 100
