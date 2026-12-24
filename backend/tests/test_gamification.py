"""Phase 8: badges, levels, certificates and profiles come from real events, once, and stay private."""
from datetime import timedelta

import pytest
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import Achievement, Certificate, Enrollment, LessonProgress, Metric, Notification, PointsTransaction, Profile, QuizAttempt, User, UserAchievement
from app.services import achievement_service as ach
from app.services import certificate_service
from app.utils.time import utcnow
from tests.conftest import bearer, get_course, login, make_user
from tests.test_ctf import B64, flag_for, submit
from tests.test_quizzes import LINUX, _correct_answers

API = "/api/v1"


@pytest.fixture()
def badges(app):
    ach.seed_defaults()


@pytest.fixture()
def sam(app, client, seeded, badges):
    user = make_user(name="Sam Student")
    return user.id, bearer(login(client))


def finish_course(client, headers, slug=LINUX):
    client.post(f"{API}/learning/courses/{slug}/enroll", headers=headers)
    results = []
    for lesson in [l for m in get_course(slug).modules for l in m.lessons]:
        if lesson.quiz:
            r = client.post(f"{API}/learning/quizzes/{lesson.quiz.id}/attempts", json={"answers": _correct_answers(lesson.quiz)}, headers=headers)
        else:
            r = client.post(f"{API}/learning/lessons/{lesson.id}/complete", headers=headers)
        assert r.status_code in (200, 201), r.get_json()
        results.append(r.get_json()["data"])
    return results


def titles(user_id):
    return {b["title"] for b in ach.earned(user_id)}


def get(client, headers, path, status=200):
    r = client.get(API + path, headers=headers)
    assert r.status_code == status, r.get_json()
    return r.get_json().get("data")


# --------------------------------------------------------------------------- achievements
def test_every_metric_can_be_measured_and_starts_at_zero(app):
    user = make_user()
    assert set(ach.METRICS) == set(Metric.LABELS)
    assert ach.measure(user.id, Metric.LABELS) == dict.fromkeys(Metric.LABELS, 0)
    assert {d[4] for d in ach.DEFAULTS} == set(Metric.LABELS)


def test_real_events_earn_badges_once_and_pay_through_the_ledger(client, sam):
    user_id, headers = sam
    results = finish_course(client, headers)
    first = results[0].get("new_achievements") or results[0]["enrollment"]["new_achievements"]
    assert [a["title"] for a in first] == ["First Steps"]
    assert titles(user_id) == {"First Steps", "Course Graduate"}
    ledger = db.session.execute(db.select(PointsTransaction).filter_by(user_id=user_id, reason="achievement")).scalars().all()
    assert sorted(t.amount for t in ledger) == [10, 50]
    finish_course(client, headers)  # all of it again
    page = get(client, headers, "/me/achievements")["achievements"]
    assert page["earned_count"] == 2 and page["total"] == 16 and page["level"]["points"] == 60
    lessons = next(b for b in page["items"] if b["title"] == "Steady Learner")
    done = db.session.query(LessonProgress).filter_by(user_id=user_id).count()
    assert lessons["earned_at"] is None and lessons["value"] == done and lessons["progress_percent"] == done * 10
    assert db.session.query(Notification).filter_by(user_id=user_id, type="achievement").count() == 3  # 2 badges + certificate


def test_flag_earns_badge_and_wrong_flag_does_not(client, sam):
    user_id, headers = sam
    token = headers["Authorization"].split()[1]
    assert submit(client, token, B64, "CA{wrong}").get_json()["data"]["result"]["new_achievements"] == []
    result = submit(client, token, B64, flag_for(B64)).get_json()["data"]["result"]
    assert [a["title"] for a in result["new_achievements"]] == ["First Flag"]
    assert result["total_points"] == result["points_awarded"] + 10
    assert ach.measure(user_id, ["points_earned"])["points_earned"] == result["points_awarded"]  # bonus is not counted


def test_streak_badge_uses_the_learners_own_days(client, sam):
    user_id, headers = sam
    ids = [l.id for m in get_course(LINUX).modules for l in m.lessons][:3]
    noon = utcnow().replace(hour=12, minute=0, second=0, microsecond=0) - timedelta(days=5)
    # 18:00 and 19:00 UTC are one UTC day, but 23:30 and 00:30 (two days) in India.
    for lesson_id, at in zip(ids, (noon + timedelta(hours=6), noon + timedelta(hours=7), noon + timedelta(days=1, hours=7))):
        db.session.add(LessonProgress(user_id=user_id, lesson_id=lesson_id, completed_at=at))
    db.session.commit()
    assert ach.measure(user_id, ["streak_days"])["streak_days"] == 2
    get(client, headers, "/me/achievements")
    assert "Three in a Row" not in titles(user_id)
    get(client, headers, "/me/dashboard?utc_offset_minutes=330")
    assert db.session.get(Profile, user_id).utc_offset_minutes == 330
    get(client, headers, "/me/dashboard")  # without an offset the stored one stays
    assert db.session.get(Profile, user_id).utc_offset_minutes == 330
    get(client, headers, "/me/achievements")
    assert "Three in a Row" in titles(user_id)


def test_staff_and_disabled_accounts_earn_nothing(app, client, seeded, badges):
    ian = make_user(email="ian@example.com", roles=("student", "instructor"), name="Ian")
    finish_course(client, bearer(login(client, "ian@example.com")))
    assert titles(ian.id) == set() and ach.total_points(ian.id) == 0
    assert db.session.query(Certificate).filter_by(user_id=ian.id).count() == 1  # the course itself was completed


def test_award_problem_never_loses_the_lesson(client, sam, monkeypatch):
    user_id, headers = sam

    def broken(_):
        raise SQLAlchemyError("boom")

    with monkeypatch.context() as m:
        m.setattr(ach, "_award", broken)
        finish_course(client, headers)
    assert titles(user_id) == set() and db.session.query(LessonProgress).filter_by(user_id=user_id).count() > 0
    get(client, headers, "/me/achievements")  # caught up here
    assert titles(user_id) == {"First Steps", "Course Graduate"}


def test_levels():
    assert [ach.level_for(p)["level"] for p in (-5, 0, 99, 100, 299, 300, 1000)] == [1, 1, 1, 2, 2, 3, 5]
    level = ach.level_for(200)
    assert (level["level_start"], level["next_level_at"], level["progress_percent"]) == (100, 300, 50)
    assert ach.level_for(10**6)["name"] == "Legend"


NEW = {"title": "Two Lessons", "description": "Complete 2 lessons.", "category": "learning", "metric": "lessons_completed", "threshold": 2, "points": 5}


def test_admin_manages_achievements(client, sam):
    user_id, student = sam
    make_user(email="admin@example.com", roles=("admin",))
    admin, instructor = bearer(login(client, "admin@example.com")), bearer(login(client, "instructor@example.com"))
    url = f"{API}/manage/achievements"
    for headers in (student, instructor):
        assert client.get(url, headers=headers).status_code == 403
        assert client.post(url, json=NEW, headers=headers).status_code == 403
        assert client.patch(f"{url}/1", json={"points": 999}, headers=headers).status_code == 403
        assert client.delete(f"{url}/1", headers=headers).status_code == 403
    for bad in ({"metric": "coffee"}, {"threshold": 0}, {"points": 5000}, {"slug": "x"}, {"title": "   "}):
        assert client.post(url, json={**NEW, **bad}, headers=admin).status_code == 422, bad
    r = client.post(url, json=NEW, headers=admin)
    assert r.status_code == 201
    new_id = r.get_json()["data"]["achievement"]["id"]
    assert client.post(url, json=NEW, headers=admin).status_code == 409
    assert client.patch(f"{url}/{new_id}", json={"threshold": 3}, headers=admin).status_code == 200
    finish_course(client, student)
    assert "Two Lessons" in titles(user_id)
    assert client.patch(f"{url}/{new_id}", json={"threshold": 1}, headers=admin).status_code == 409
    assert client.delete(f"{url}/{new_id}", headers=admin).status_code == 409
    assert client.patch(f"{url}/{new_id}", json={"title": "Few Lessons", "is_active": False}, headers=admin).status_code == 200
    page = get(client, student, "/me/achievements")["achievements"]
    assert any(b["title"] == "Few Lessons" and b["earned_at"] for b in page["items"])  # switched off, but kept
    unused = db.session.execute(db.select(Achievement.id).filter_by(slug="bookworm")).scalar_one()
    assert client.delete(f"{url}/{unused}", headers=admin).status_code == 200
    assert ach.seed_defaults() == 1  # only the missing one comes back


# --------------------------------------------------------------------------- certificates
def test_certificate_is_issued_on_completion_and_can_be_verified(client, sam):
    user_id, headers = sam
    client.post(f"{API}/learning/courses/{LINUX}/enroll", headers=headers)
    assert get(client, headers, "/me/certificates")["certificates"] == []
    finish_course(client, headers)
    [mine] = get(client, headers, "/me/certificates")["certificates"]
    db.session.get(User, user_id).full_name = "Changed Later"
    get_course(LINUX).title = "Renamed"
    db.session.commit()
    public = get(client, {}, f"/certificates/{mine['code'].lower()}")["certificate"]
    assert public["valid"] and public["learner_name"] == "Sam Student" and public["course_title"] != "Renamed"
    assert set(public) == {"code", "learner_name", "course_title", "instructor_name", "completed_at", "issued_at", "valid", "revoked_at"}
    get(client, {}, "/certificates/CA-AAAA-AAAA-AAAA-AAAA", 404)
    assert client.get(f"{API}/me/certificates").status_code == 401


def test_older_completions_get_their_certificate_once_and_own_courses_never(app, client, sam, seeded):
    user_id, headers = sam
    course = get_course(LINUX)
    for uid in (user_id, seeded.id):
        db.session.add(Enrollment(user_id=uid, course_id=course.id, completed_at=utcnow() - timedelta(days=9)))
    db.session.commit()
    result = app.test_cli_runner().invoke(args=["award-achievements"])
    assert "Awarded 1 achievement(s) and 1 certificate(s)." in result.output, result.output
    assert "Awarded 0 achievement(s) and 0 certificate(s)." in app.test_cli_runner().invoke(args=["award-achievements"]).output
    [c] = db.session.execute(db.select(Certificate)).scalars().all()
    assert c.user_id == user_id and c.completed_at < c.issued_at


def test_admin_revokes_and_restores(client, sam):
    _, headers = sam
    finish_course(client, headers)
    make_user(email="admin@example.com", roles=("admin",))
    admin, instructor = bearer(login(client, "admin@example.com")), bearer(login(client, "instructor@example.com"))
    url = f"{API}/manage/certificates"
    for h in (headers, instructor):
        assert client.get(url, headers=h).status_code == 403 and client.post(f"{url}/1/revoke", json={"reason": "x"}, headers=h).status_code == 403
    [row] = get(client, admin, "/manage/certificates?search=sam")["items"]
    assert get(client, admin, "/manage/certificates?search=%25")["items"] == []
    assert client.post(f"{url}/{row['id']}/revoke", json={"reason": " "}, headers=admin).status_code == 422
    assert client.post(f"{url}/{row['id']}/revoke", json={"reason": "Shared account"}, headers=admin).status_code == 200
    assert client.post(f"{url}/{row['id']}/revoke", json={"reason": "again"}, headers=admin).status_code == 409
    public = get(client, {}, f"/certificates/{row['code']}")["certificate"]
    assert public["valid"] is False and "Shared account" not in str(public)
    assert get(client, headers, "/me/certificates")["certificates"][0]["revoked_reason"] == "Shared account"
    finish_course(client, headers)
    assert db.session.query(Certificate).count() == 1  # finishing again does not get around it
    assert client.post(f"{url}/{row['id']}/restore", headers=admin).status_code == 200
    assert get(client, {}, f"/certificates/{row['code']}")["certificate"]["valid"]


def test_codes_are_random():
    codes = {certificate_service.new_code() for _ in range(500)}
    assert len(codes) == 500 and all(len(c) == 22 for c in codes)


# --------------------------------------------------------------------------- public profiles
def test_public_profile_respects_privacy(client, sam):
    user_id, headers = sam
    finish_course(client, headers)
    make_user(email="other@example.com", name="Olga")
    other = bearer(login(client, "other@example.com"))
    url = f"/learners/{user_id}"
    assert client.get(API + url).status_code == 401
    get(client, other, url, 404)  # private by default, same answer as for an unknown id
    get(client, other, "/learners/99999", 404)
    assert get(client, headers, url)["learner"]["is_public"] is False  # own preview
    client.patch(f"{API}/me/profile", json={"is_public": True}, headers=headers)
    learner = get(client, other, url)["learner"]
    assert learner["level"]["points"] == 60 and len(learner["achievements"]) == 2 and len(learner["completed_courses"]) == 1
    assert "example.com" not in str(learner) and "CA-" not in str(learner)
    entry = get(client, other, "/ctf/leaderboard")["entries"][0]
    assert entry["user_id"] == user_id and entry["has_profile"] is True
    client.patch(f"{API}/me/profile", json={"show_on_leaderboard": False}, headers=headers)
    assert get(client, other, url)["learner"]["level"] is None
    db.session.get(User, user_id).is_active = False
    db.session.commit()
    get(client, other, url, 404)


# --------------------------------------------------------------------------- analytics
def test_student_analytics(client, sam):
    user_id, headers = sam
    token = headers["Authorization"].split()[1]
    empty = get(client, headers, "/me/analytics")["analytics"]
    assert empty["quizzes"] == [] and empty["labs"]["average_best_score"] is None and all(c["accuracy"] is None for c in empty["challenges"])
    finish_course(client, headers)
    submit(client, token, B64, "CA{no}")
    submit(client, token, B64, flag_for(B64))
    a = get(client, headers, "/me/analytics?days=7")["analytics"]
    assert len(a["points"]) == 7 and sum(d["count"] for d in a["points"]) == ach.total_points(user_id) == a["level"]["points"]
    crypto = next(c for c in a["challenges"] if c["category"] == "cryptography")
    assert (crypto["attempts"], crypto["solved"], crypto["accuracy"]) == (2, 1, 50.0)
    assert a["quizzes"][0]["average_best"] == 100 and a["courses"][0]["progress_percent"] == 100
    done = db.session.query(LessonProgress).filter_by(user_id=user_id).count() + db.session.query(QuizAttempt).filter_by(user_id=user_id).count()
    assert sum(d["count"] for d in a["activity"]) == done
    assert client.get(f"{API}/me/analytics?days=8", headers=headers).status_code == 422


def test_retention(client, sam):
    user_id, headers = sam
    make_user(email="admin@example.com", roles=("admin",))
    admin = bearer(login(client, "admin@example.com"))
    assert client.get(f"{API}/analytics/admin/retention", headers=headers).status_code == 403
    now = utcnow()
    monday = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    old = monday - timedelta(weeks=4) + timedelta(days=1)
    idle = make_user(email="idle@example.com")
    for uid in (user_id, idle.id):
        db.session.get(User, uid).created_at = old
    ids = [l.id for m in get_course(LINUX).modules for l in m.lessons]
    db.session.add_all([LessonProgress(user_id=user_id, lesson_id=ids[0], completed_at=old + timedelta(hours=1)),
                        LessonProgress(user_id=user_id, lesson_id=ids[1], completed_at=old + timedelta(days=15))])
    db.session.commit()
    cohorts = get(client, admin, "/analytics/admin/retention")["retention"]["cohorts"]
    group = next(c for c in cohorts if c["students"])
    assert group["students"] == 2 and group["week_start"] == (monday - timedelta(weeks=4)).date().isoformat()
    assert [w and w["percent"] for w in group["weeks"]] == [50.0, 0.0, 50.0, None, None]
    assert all(w is None for c in cohorts if not c["students"] for w in c["weeks"])


def test_user_achievement_is_unique_in_the_database(sam):
    user_id, _ = sam
    first = db.session.execute(db.select(Achievement.id)).scalars().first()
    db.session.add_all([UserAchievement(user_id=user_id, achievement_id=first, value=1) for _ in range(2)])
    with pytest.raises(SQLAlchemyError):
        db.session.commit()
    db.session.rollback()
