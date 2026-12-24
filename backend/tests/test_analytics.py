"""Phase 7: numbers are counted from real rows, scoped by role, and exported safely."""
from datetime import timedelta

import pytest

from app.extensions import db
from app.models import AuditLog, Challenge, ChallengeSubmission, Course, Enrollment, LabSession, User
from app.services import achievement_service, authoring_service
from app.services.analytics_service import REPORTS, _csv_cell
from app.utils.time import utcnow
from tests.conftest import bearer, get_course, login, make_user
from tests.lab_helpers import make_lab

URL = "/api/v1/analytics"
LINUX = "linux-command-line-fundamentals"


@pytest.fixture()
def world(app, client, seeded):
    """Ivy's 4-lesson course: Amy did everything, Bob one lesson long ago, Cy enrolled today."""
    make_user(email="ian@example.com", roles=("instructor",), name="Ian Other")
    make_user(email="admin@example.com", roles=("admin",), name="Ada Admin")
    amy, bob, cy = (make_user(email=f"{n.lower()}@example.com", name=f"{n} Learner") for n in ("Amy", "Bob", "Cy"))
    tokens = {n: bearer(login(app.test_client(), email=f"{n}@example.com")) for n in ("instructor", "ian", "admin", "amy", "bob", "cy")}
    course = get_course(LINUX)
    lessons = [(l.id, l.quiz.id if l.quiz else None, {str(q.id): [o.id for o in q.options if o.is_correct] for q in l.quiz.questions} if l.quiz else None)
               for m in course.modules for l in m.lessons]
    for n in ("amy", "bob", "cy"):
        client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=tokens[n])
    quiz_id = next(q for _, q, _ in lessons if q)
    client.post(f"/api/v1/learning/quizzes/{quiz_id}/attempts", json={"answers": {}}, headers=tokens["amy"])  # 0 %, then 100 %
    for lesson_id, quiz, answers in lessons:
        r = (client.post(f"/api/v1/learning/quizzes/{quiz}/attempts", json={"answers": answers}, headers=tokens["amy"]) if quiz
             else client.post(f"/api/v1/learning/lessons/{lesson_id}/complete", headers=tokens["amy"]))
        assert r.status_code in (200, 201), r.get_json()
    client.post(f"/api/v1/learning/lessons/{lessons[0][0]}/complete", headers=tokens["bob"])
    enrollment = db.session.execute(db.select(Enrollment).filter_by(user_id=bob.id)).unique().scalar_one()
    enrollment.last_activity_at = utcnow() - timedelta(days=30)
    db.session.commit()
    return {"tokens": tokens, "course_id": course.id, "amy": amy.id, "bob": bob.id, "cy": cy.id, "ivy": course.instructor_id, "quiz": quiz_id}


def get(client, world, who, path):
    r = client.get(URL + path, headers=world["tokens"][who])
    assert r.status_code == 200, r.get_json()
    return r.get_json()["data"]


def test_access_rules(client, world):
    cid = world["course_id"]
    staff = ["/instructor/overview", f"/courses/{cid}", f"/courses/{cid}/learners", f"/courses/{cid}/learners/{world['amy']}"]
    admin = ["/admin/overview", "/admin/reports/students", "/admin/reports/students/csv"]
    t = world["tokens"]
    for path in staff + admin:
        assert client.get(URL + path).status_code == 401
        assert client.get(URL + path, headers=t["amy"]).status_code == 403
    for path in admin:
        assert client.get(URL + path, headers=t["instructor"]).status_code == 403
    for path in staff[1:]:  # another instructor's course does not exist for Ian
        assert client.get(URL + path, headers=t["ian"]).status_code == 404
    assert client.get(f"{URL}/courses/{cid}/learners/{world['ivy']}", headers=t["instructor"]).status_code == 404  # not enrolled
    assert client.get(f"{URL}/admin/overview?days=8", headers=t["admin"]).status_code == 422


def test_course_analytics(client, world):
    a = get(client, world, "instructor", f"/courses/{world['course_id']}?days=7")["analytics"]
    n = a["totals"]["lessons"]
    assert a["totals"]["enrollments"] == 3 and a["totals"]["completions"] == 1 and a["totals"]["completion_rate"] == 33.3
    assert a["totals"]["average_progress"] == round(100 * (n + 1) / (3 * n), 1)
    assert a["lessons"][0]["completed"] == 2 and a["lessons"][0]["percent"] == 66.7 and a["lessons"][-1]["completed"] == 1
    assert len(a["enrollment_trend"]) == 7 and a["enrollment_trend"][-1]["count"] == 3
    quiz = next(q for q in a["quizzes"] if q["id"] == world["quiz"])
    assert (quiz["attempts"], quiz["learners"], quiz["passed"], quiz["pass_rate"], quiz["average_best"]) == (2, 1, 1, 100.0, 100.0)


def test_learners_and_their_status(client, world):
    base = f"/courses/{world['course_id']}/learners"
    data = get(client, world, "instructor", base)
    assert [(i["full_name"], i["status"]) for i in data["items"]] == [
        ("Bob Learner", "needs_attention"), ("Cy Learner", "not_started"), ("Amy Learner", "completed")]
    assert data["summary"] == {"needs_attention": 1, "not_started": 1, "in_progress": 0, "completed": 1}
    assert "@example.com" not in str(data)  # instructors see names, not addresses
    assert [i["full_name"] for i in get(client, world, "instructor", base + "?search=AMY")["items"]] == ["Amy Learner"]
    assert get(client, world, "instructor", base + "?search=%25")["items"] == []  # % is text, not a wildcard
    assert get(client, world, "instructor", base + "?status=completed&per_page=1")["pagination"]["total"] == 1
    detail = get(client, world, "instructor", f"{base}/{world['bob']}")["learner"]
    assert sum(l["completed_at"] is not None for l in detail["lessons"]) == 1


def test_instructor_overview_counts_only_own_content(client, world):
    mine = get(client, world, "instructor", "/instructor/overview")["overview"]
    assert mine["totals"]["learners"] == 3 and mine["totals"]["enrollments"] == 3
    assert sum(d["count"] for d in mine["enrollment_trend"]) == 3
    assert mine["courses"][0]["id"] == world["course_id"] and mine["challenges"] and mine["labs"]
    for who in ("ian", "admin"):
        other = get(client, world, who, "/instructor/overview")["overview"]
        assert other["courses"] == [] and other["labs"] == [] and other["totals"]["completion_rate"] is None


def test_admin_overview(client, world):
    ivy = db.session.get(User, world["ivy"])
    draft = authoring_service.create_course(ivy, {"title": "Waiting course"})
    module = authoring_service.add_module(ivy, draft.id, {"title": "M"})
    authoring_service.add_lesson(ivy, module.id, {"title": "L"})
    authoring_service.submit_course(ivy, draft.id, "please check")
    flagged = db.session.execute(db.select(Challenge)).scalars().first()
    db.session.add_all(ChallengeSubmission(user_id=world["cy"], challenge_id=flagged.id, is_correct=c) for c in (False, True, True))
    db.session.commit()
    o = get(client, world, "admin", "/admin/overview?days=7")["overview"]
    t = o["totals"]
    assert (t["users"], t["new_users"], t["active_learners"], t["instructors"]) == (6, 6, 3, 2)
    assert t["challenges_solved"] == 1  # the second correct flag is not a second solve
    assert t["enrollments"] == 3 and t["active_labs"] == 0
    assert o["activity_by_type"]["flags"] == 3 and sum(d["count"] for d in o["activity"]) == sum(o["activity_by_type"].values())
    [item] = o["review_queue"]
    assert (item["type"], item["note"], item["author"], item["link"]) == ("course", "please check", "Ivy Instructor", f"/app/admin/courses?edit={draft.id}")
    assert any(a["actor"] == "Ivy Instructor" for a in o["recent_activity"])


def test_days_follow_the_viewers_clock(client, world):
    row = db.session.execute(db.select(Enrollment).filter_by(user_id=world["cy"])).unique().scalar_one()
    offset = 330
    midnight = (utcnow() + timedelta(minutes=offset)).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(minutes=offset)
    for moment, today in ((midnight + timedelta(seconds=1), 3), (midnight - timedelta(seconds=1), 2)):
        row.enrolled_at = moment
        db.session.commit()
        a = get(client, world, "instructor", f"/courses/{world['course_id']}?days=7&utc_offset_minutes={offset}")["analytics"]
        # Amy and Bob enrolled just now, which is today everywhere
        assert a["enrollment_trend"][-1]["count"] == today and a["enrollment_trend"][-2]["count"] == 3 - today


def test_reports(client, world):
    achievement_service.seed_defaults()
    lab = make_lab(slug="report-lab")
    now = utcnow()
    db.session.add(LabSession(user_id=world["amy"], lab_id=lab.id, status="completed", started_at=now - timedelta(minutes=30), ended_at=now,
                              expires_at=now, score_percent=100))
    db.session.commit()
    found = {name: get(client, world, "admin", f"/admin/reports/{name}")["report"] for name in REPORTS}
    for r in found.values():
        assert r["rows"] and all(set(row) == {c["key"] for c in r["columns"]} for row in r["rows"])
    course = found["courses"]["rows"][0]
    assert (course["enrollments"], course["completions"], course["instructor"]) == (3, 1, "Ivy Instructor")
    assert found["courses"]["rows"][-1]["completion_rate"] is None  # nobody enrolled: no rate, not 0 %
    amy = next(r for r in found["students"]["rows"] if r["name"] == "Amy Learner")
    assert (amy["courses_completed"], amy["labs"], amy["quiz_average"]) == (1, 1, 100.0)
    used = next(r for r in found["labs"]["rows"] if r["title"] == "Report Lab")
    assert (used["sessions"], used["completed"], used["minutes"]) == (1, 1, 30)
    assert next(r for r in found["instructors"]["rows"] if r["name"] == "Ivy Instructor")["learners"] == 3
    assert found["growth"]["rows"][0]["total"] == 6 and found["activity"]["rows"][0]["active"] == 2
    assert client.get(f"{URL}/admin/reports/passwords", headers=world["tokens"]["admin"]).status_code == 404


def test_csv_is_safe_and_audited(client, world):
    db.session.get(User, world["amy"]).full_name = '=HYPERLINK("http://evil.example")'
    db.session.commit()
    r = client.get(f"{URL}/admin/reports/students/csv", headers=world["tokens"]["admin"])
    text = r.get_data().decode("utf-8-sig")
    assert r.mimetype == "text/csv" and "attachment" in r.headers["Content-Disposition"]
    assert text.startswith("Student,E-mail,") and "\"'=HYPERLINK(" in text
    assert [_csv_cell(v) for v in ("-1", " +x", "\tx", -1, None, "ok")] == ["'-1", "' +x", "'\tx", -1, "", "ok"]
    entry = db.session.execute(db.select(AuditLog).filter_by(action="report.exported")).scalar_one()
    assert entry.target_id == "students"


def test_empty_platform(app, client):
    make_user(email="admin@example.com", roles=("admin",))
    headers = bearer(login(client, email="admin@example.com"))
    assert client.get(f"{URL}/admin/overview", headers=headers).get_json()["data"]["overview"]["totals"]["users"] == 1
    assert client.get(f"{URL}/instructor/overview", headers=headers).get_json()["data"]["overview"]["totals"]["average_progress"] is None
    for name in REPORTS:
        assert client.get(f"{URL}/admin/reports/{name}", headers=headers).status_code == 200
    assert db.session.execute(db.select(Course)).first() is None
