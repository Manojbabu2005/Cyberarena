"""
FILE: tools/load_test.py

PURPOSE:
    Measures how the API behaves with many users at once (spec Part 15:
    100 concurrent authenticated users). It is a measuring tool, not a test:
    results depend on the computer, so it never runs with pytest.

USAGE (PowerShell, in the backend folder; see docs/TESTING_REPORT.md):
    1. An empty PostgreSQL database with "test" in its name:
         $env:DATABASE_URL = "postgresql+psycopg://.../cyberarena_load_test"
         python -m flask --app run db upgrade
         python tools/load_test.py prepare
    2. The server, without rate limits because all users share one address:
         $env:FLASK_DEBUG = "0"; $env:RATELIMIT_ENABLED = "false"; python run.py
    3. In a second terminal:
         python tools/load_test.py run --users 100 --seconds 30

    `python tools/load_test.py profile` prints SQL statements and time per page
    for one user, without a server. Start there when a page is slow.

SAFETY:
    `prepare` writes thousands of rows, so it refuses any database without
    "test" in its name. `run` only talks to this computer.
"""
import argparse
import random
import sys
import threading
import time
from collections import defaultdict
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

PASSWORD = "LoadTest12345"  # accounts exist only in the throwaway database
USERS, COURSES, LESSONS = 2000, 40, 10

# What learners do, and how often relative to each other.
READS = [
    ("/me/dashboard", 6), ("/me/notifications/unread-count", 10), ("/catalog/courses", 4), ("/learning/enrollments", 3),
    ("/ctf/challenges", 3), ("/ctf/leaderboard", 3), ("/labs/catalog", 2), ("/me/achievements", 2), ("/me/analytics", 1),
    ("/me/notifications", 2), ("/me/announcements", 1), ("/me/profile", 2),
]
STAFF_READS = [
    "/admin/users", "/admin/audit-logs", "/analytics/admin/overview", "/analytics/admin/retention", "/analytics/instructor/overview",
    "/analytics/admin/reports/courses", "/analytics/admin/reports/students", "/analytics/admin/reports/challenges",
    "/analytics/admin/reports/labs", "/analytics/admin/reports/instructors", "/analytics/admin/reports/achievements",
    "/analytics/courses/1", "/analytics/courses/1/learners", "/manage/courses", "/manage/challenges", "/manage/labs",
    "/manage/learning-paths", "/manage/announcements", "/manage/certificates", "/manage/achievements",
]


def prepare():
    from app import create_app
    from app.extensions import db
    from app.models import (Challenge, ChallengeSubmission, Course, Enrollment, Lesson, LessonProgress, Module, Notification, PointsTransaction,
                            Profile, Role, User)
    from app.security.passwords import hash_password
    from app.seed.sample_challenges import seed_challenges
    from app.seed.sample_content import seed
    from app.seed.sample_labs import seed_labs
    from app.services import achievement_service
    from app.utils.time import utcnow

    app = create_app()
    with app.app_context():
        if "test" not in (db.engine.url.database or ""):
            sys.exit("Refused: the database name must contain 'test'.")
        rng, now = random.Random(9), utcnow()
        hashed = hash_password(PASSWORD)
        staff = User(email="staff@load.test", full_name="Load Staff", password_hash=hashed, email_verified_at=now, profile=Profile(skills=[]))
        staff.roles = [Role.get_or_create(r) for r in ("admin", "instructor", "student")]
        db.session.add(staff)
        db.session.commit()
        seed(staff), seed_challenges(staff), seed_labs(staff), achievement_service.seed_defaults()

        for c in range(COURSES):
            course = Course(slug=f"load-{c}", title=f"Load course {c}", summary="Load", description="Load", instructor_id=staff.id, status="published", published_at=now)
            module = Module(title="Module", position=1)
            module.lessons = [Lesson(title=f"Lesson {n}", position=n, content="Text " * 200, estimated_minutes=5) for n in range(1, LESSONS + 1)]
            course.modules = [module]
            db.session.add(course)
        student = Role.get_or_create("student")
        users = [User(email=f"u{i}@load.test", full_name=f"Learner {i}", password_hash=hashed, email_verified_at=now,
                      created_at=now - timedelta(days=rng.randrange(120)), profile=Profile(skills=[]), roles=[student]) for i in range(USERS)]
        db.session.add_all(users)
        db.session.commit()

        user_ids = [u.id for u in users]
        lessons = defaultdict(list)
        for course_id, lesson_id in db.session.execute(db.select(Module.course_id, Lesson.id).join(Lesson, Lesson.module_id == Module.id)):
            lessons[course_id].append(lesson_id)
        challenges = list(db.session.execute(db.select(Challenge.id, Challenge.points)))
        rows = defaultdict(list)
        for uid in user_ids:
            for course_id in rng.sample(sorted(lessons), 5):
                done = rng.randint(0, len(lessons[course_id]))
                finished = done == len(lessons[course_id])
                rows[Enrollment].append({"user_id": uid, "course_id": course_id, "enrolled_at": now - timedelta(days=60), "completed_at": now if finished else None})
                rows[LessonProgress] += [{"user_id": uid, "lesson_id": i, "completed_at": now - timedelta(days=rng.randrange(60))} for i in lessons[course_id][:done]]
            for challenge_id, points in rng.sample(challenges, 3):
                at = now - timedelta(days=rng.randrange(60))
                rows[ChallengeSubmission].append({"user_id": uid, "challenge_id": challenge_id, "is_correct": True, "submitted_preview": None, "created_at": at})
                rows[PointsTransaction].append({"user_id": uid, "amount": points, "reason": "challenge_solved", "source_type": "challenge", "source_id": challenge_id,
                                                "description": "Load", "created_at": at})
            rows[Notification] += [{"user_id": uid, "type": "account", "title": f"Note {n}", "is_read": n > 3} for n in range(15)]
        for model, values in rows.items():
            columns = {c.key for c in model.__mapper__.columns}
            db.session.execute(db.insert(model), [{k: v for k, v in row.items() if k in columns} for row in values])
            print(f"{model.__tablename__}: {len(values)} rows")
        db.session.commit()
        db.session.execute(db.text("ANALYZE"))
        db.session.commit()


def profile():
    from sqlalchemy import event

    from app import create_app
    from app.extensions import db

    app = create_app(overrides={"RATELIMIT_ENABLED": False})
    statements = [0]
    with app.app_context():
        event.listen(db.engine, "before_cursor_execute", lambda *a: statements.__setitem__(0, statements[0] + 1))
    client = app.test_client()
    print(f"{'page':50} {'SQL':>5} {'ms':>7} {'kB':>7}")
    for email, paths in (("u1@load.test", [p for p, _ in READS]), ("staff@load.test", STAFF_READS)):
        token = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD}).get_json()["data"]["access_token"]
        for path in paths:
            for _ in range(2):  # the second round has warm caches
                statements[0], start = 0, time.perf_counter()
                response = client.get(f"/api/v1{path}", headers={"Authorization": f"Bearer {token}"})
                elapsed = (time.perf_counter() - start) * 1000
            print(f"{path:50} {statements[0]:5} {elapsed:7.0f} {len(response.data) / 1024:7.1f}" + ("" if response.status_code == 200 else f"  HTTP {response.status_code}"))


def percentile(values, p):
    return sorted(values)[min(len(values) - 1, int(len(values) * p / 100))]


def run(base, users, seconds, think):
    import requests

    if not base.startswith(("http://localhost", "http://127.0.0.1")):
        sys.exit("Refused: this tool only tests a server on this computer.")
    times, errors, lock = defaultdict(list), defaultdict(int), threading.Lock()
    ready, stop = threading.Barrier(users + 1), threading.Event()
    paths, weights = zip(*READS)

    def call(session, method, path, name=None, **kwargs):
        start, status = time.perf_counter(), "no answer"
        try:
            response = session.request(method, base + path, timeout=60, **kwargs)
            status = response.status_code
        except requests.RequestException:
            response = None
        with lock:
            times[name or path].append((time.perf_counter() - start) * 1000)
            if response is None or status >= 400:
                errors[f"{name or path}: {status}"] += 1
        return response

    def learner(number):
        rng, session = random.Random(number), requests.Session()
        response = call(session, "POST", "/auth/login", json={"email": f"u{number}@load.test", "password": PASSWORD})
        if response is not None and response.ok:
            session.headers["Authorization"] = "Bearer " + response.json()["data"]["access_token"]
        ready.wait()
        time.sleep(rng.random() * think)
        while not stop.is_set():
            if rng.random() < 0.08:  # a write: lesson completion or a wrong flag
                call(session, "POST", "/ctf/challenges/who-is-knocking/submit", "(wrong flag)", json={"flag": "CA{load}"})
            else:
                call(session, "GET", rng.choices(paths, weights)[0])
            time.sleep(think * (0.5 + rng.random()))

    threads = [threading.Thread(target=learner, args=(i,), daemon=True) for i in range(users)]
    begin = time.perf_counter()
    for t in threads:
        t.start()
    ready.wait()
    print(f"{users} users logged in at the same moment: {time.perf_counter() - begin:.1f} s")
    logins = times.pop("/auth/login")
    print(f"  login p50 {percentile(logins, 50):.0f} ms, p95 {percentile(logins, 95):.0f} ms")
    start = time.perf_counter()
    time.sleep(seconds)
    stop.set()
    for t in threads:
        t.join(70)
    total, elapsed = [ms for values in times.values() for ms in values], time.perf_counter() - start
    print(f"\n{'request':36} {'count':>6} {'p50 ms':>8} {'p95 ms':>8} {'max ms':>8}")
    for name, values in sorted(times.items(), key=lambda item: -percentile(item[1], 95)) + [("ALL", total)]:
        print(f"{name:36} {len(values):6} {percentile(values, 50):8.0f} {percentile(values, 95):8.0f} {max(values):8.0f}")
    print(f"\n{len(total) / elapsed:.0f} requests per second, {sum(errors.values())} errors {dict(errors) or ''}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CyberArena load test")
    parser.add_argument("command", choices=["prepare", "profile", "run"])
    parser.add_argument("--base", default="http://127.0.0.1:5000/api/v1")
    parser.add_argument("--users", type=int, default=100)
    parser.add_argument("--seconds", type=int, default=30)
    parser.add_argument("--think", type=float, default=1.0, help="average pause between two requests of one user, in seconds")
    options = parser.parse_args()
    if options.command == "run":
        run(options.base, options.users, options.seconds, options.think)
    else:
        {"prepare": prepare, "profile": profile}[options.command]()
