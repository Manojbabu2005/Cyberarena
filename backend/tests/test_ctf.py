"""CTF (student side): flag secrecy, validation, scoring, hints, history, leaderboard, rate limit."""
from datetime import timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from app import create_app
from app.extensions import db
from app.models import ChallengeSubmission, Notification, PointsTransaction
from app.seed.sample_challenges import CHALLENGES
from app.utils.time import utcnow
from tests.conftest import bearer, login, make_user

B64 = "base64-is-not-encryption"
MAGIC = "magic-bytes"


def flag_for(slug):
    return next(c for c in CHALLENGES if c["slug"] == slug)["flag"]()


def student(client, email="student@example.com", name="Test User"):
    make_user(email=email, name=name)
    return login(client, email)


def submit(client, token, slug, flag):
    return client.post(f"/api/v1/ctf/challenges/{slug}/submit", json={"flag": flag}, headers=bearer(token))


def detail(client, token, slug):
    return client.get(f"/api/v1/ctf/challenges/{slug}", headers=bearer(token)).get_json()["data"]["challenge"]


def test_ctf_requires_login(client, seeded):
    assert client.get("/api/v1/ctf/challenges").status_code == 401
    assert client.post(f"/api/v1/ctf/challenges/{B64}/submit", json={"flag": "x"}).status_code == 401


def test_list_and_detail_never_expose_flags(client, seeded):
    token = student(client)
    listing = client.get("/api/v1/ctf/challenges", headers=bearer(token))
    data = listing.get_json()["data"]
    assert len(data["challenges"]) == len(CHALLENGES)
    assert {c["slug"] for c in data["categories"]} >= {"cryptography", "linux", "networking"}
    assert data["summary"] == {"points": 0, "solved": 0, "total_challenges": 6, "rank": None, "can_score": True}

    body = listing.get_data(as_text=True) + client.get(f"/api/v1/ctf/challenges/{B64}", headers=bearer(token)).get_data(as_text=True)
    assert flag_for(B64) not in body
    assert "flag_hash" not in body and "scrypt:" not in body

    challenge = detail(client, token, B64)
    assert [h["content"] for h in challenge["hints"]] == [None, None]  # locked hints hide content
    assert [h["cost"] for h in challenge["hints"]] == [10, 20]


def test_filters(client, seeded):
    token = student(client)
    get = lambda q: client.get(f"/api/v1/ctf/challenges?{q}", headers=bearer(token)).get_json()["data"]["challenges"]
    assert {c["category"] for c in get("category=cryptography")} == {"cryptography"}
    assert [c["slug"] for c in get("difficulty=intermediate")] == [MAGIC]
    assert [c["slug"] for c in get("search=knocking")] == ["who-is-knocking"]
    assert client.get("/api/v1/ctf/challenges?category=nope", headers=bearer(token)).status_code == 422


def test_wrong_flag_is_recorded_without_points(client, seeded):
    token = student(client)
    response = submit(client, token, B64, "CA{guess}")
    assert response.status_code == 200
    result = response.get_json()["data"]["result"]
    assert result["correct"] is False and result["points_awarded"] == 0
    row = db.session.execute(db.select(ChallengeSubmission)).scalar_one()
    assert row.is_correct is False and row.submitted_preview == "CA{guess}"
    assert db.session.execute(db.select(PointsTransaction)).first() is None


def test_correct_flag_awards_points_once(client, seeded):
    token = student(client)
    first = submit(client, token, B64, flag_for(B64)).get_json()["data"]["result"]
    assert first == {**first, "correct": True, "already_solved": False, "points_awarded": 50, "total_points": 50}

    again = submit(client, token, B64, "  " + flag_for(B64) + "  ").get_json()["data"]["result"]
    assert again["correct"] is True and again["already_solved"] is True and again["points_awarded"] == 0
    assert again["total_points"] == 50

    ledger = db.session.execute(db.select(PointsTransaction)).scalars().all()
    assert [(t.amount, t.reason, t.source_type) for t in ledger] == [(50, "challenge_solved", "challenge")]
    correct_rows = db.session.execute(db.select(ChallengeSubmission).filter_by(is_correct=True)).scalars().all()
    assert len(correct_rows) == 2 and all(r.submitted_preview is None for r in correct_rows)  # flag text never stored

    challenge = detail(client, token, B64)
    assert challenge["solved"] is True and challenge["points_awarded"] == 50
    assert all(h["content"] for h in challenge["hints"])  # hints are free to read after solving
    assert db.session.execute(db.select(Notification).filter_by(type="challenge_solved")).scalar_one()


def test_database_blocks_a_second_award(client, seeded):
    """Even a buggy or racing code path cannot insert a duplicate reward."""
    user = make_user()
    for _ in range(2):
        db.session.add(PointsTransaction(user_id=user.id, amount=50, reason="challenge_solved", source_type="challenge", source_id=1))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_hint_cost_is_deducted_from_award(client, seeded):
    token = student(client)
    hint_id = detail(client, token, B64)["hints"][0]["id"]
    unlocked = client.post(f"/api/v1/ctf/challenges/{B64}/hints/{hint_id}/unlock", headers=bearer(token))
    assert unlocked.status_code == 200 and "Base64" in unlocked.get_json()["data"]["hint"]["content"]
    client.post(f"/api/v1/ctf/challenges/{B64}/hints/{hint_id}/unlock", headers=bearer(token))  # double click
    assert detail(client, token, B64)["hint_penalty"] == 10
    result = submit(client, token, B64, flag_for(B64)).get_json()["data"]["result"]
    assert result["points_awarded"] == 40
    assert client.post(f"/api/v1/ctf/challenges/{B64}/hints/999/unlock", headers=bearer(token)).status_code == 404


def test_case_rules(client, seeded):
    token = student(client)
    # magic-bytes is case-insensitive
    assert submit(client, token, MAGIC, flag_for(MAGIC).upper()).get_json()["data"]["result"]["correct"] is True
    # base64 challenge is case-sensitive
    assert submit(client, token, B64, flag_for(B64).upper()).get_json()["data"]["result"]["correct"] is False


def test_staff_can_test_but_never_score(client, seeded):
    make_user(email="admin@example.com", roles=("admin",))
    for email in ("instructor@example.com", "admin@example.com"):
        token = login(client, email)
        result = submit(client, token, B64, flag_for(B64)).get_json()["data"]["result"]
        assert result["correct"] is True and result["points_awarded"] == 0
        assert "do not earn points" in result["message"]
    assert db.session.execute(db.select(PointsTransaction)).first() is None


def test_submission_body_is_strict(client, seeded):
    token = student(client)
    response = client.post(f"/api/v1/ctf/challenges/{B64}/submit", json={"flag": "x", "points": 999}, headers=bearer(token))
    assert response.status_code == 422
    assert client.post(f"/api/v1/ctf/challenges/{B64}/submit", json={}, headers=bearer(token)).status_code == 422
    assert submit(client, token, "does-not-exist", "x").status_code == 404


def test_history_is_own_only(client, seeded):
    alice = student(client, "alice@example.com", "Alice")
    submit(client, alice, B64, "CA{nope}")
    submit(client, alice, B64, flag_for(B64))
    bob = student(client, "bob@example.com", "Bob")
    assert client.get("/api/v1/ctf/submissions", headers=bearer(bob)).get_json()["data"]["items"] == []

    items = client.get("/api/v1/ctf/submissions", headers=bearer(alice)).get_json()["data"]["items"]
    assert [(i["correct"], i["submitted"]) for i in items] == [(True, None), (False, "CA{nope}")]
    points = client.get("/api/v1/ctf/points", headers=bearer(alice)).get_json()["data"]
    assert points["total"] == 50 and points["transactions"][0]["description"] == "Solved: Base64 is not encryption"


def test_leaderboard_ranking_weekly_and_privacy(client, seeded):
    alice = student(client, "alice@example.com", "Alice")
    bob = student(client, "bob@example.com", "Bob")
    carol = student(client, "carol@example.com", "Carol")
    submit(client, alice, B64, flag_for(B64))                 # 50
    submit(client, bob, "who-is-knocking", flag_for("who-is-knocking"))  # 100
    submit(client, carol, B64, flag_for(B64))                 # 50, later than Alice

    board = client.get("/api/v1/ctf/leaderboard", headers=bearer(alice)).get_json()["data"]
    assert [(e["name"], e["rank"], e["points"], e["solved"]) for e in board["entries"]] == [
        ("Bob", 1, 100, 1), ("Alice", 2, 50, 1), ("Carol", 3, 50, 1)]
    assert board["me"]["rank"] == 2 and "@" not in str(board)

    # Bob's points become 10 days old: gone from the weekly board, still all-time.
    old = db.session.execute(db.select(PointsTransaction).filter_by(amount=100)).scalar_one()
    old.created_at = utcnow() - timedelta(days=10)
    db.session.commit()
    weekly = client.get("/api/v1/ctf/leaderboard?period=weekly", headers=bearer(alice)).get_json()["data"]
    assert [e["name"] for e in weekly["entries"]] == ["Alice", "Carol"]

    # Alice hides herself: others do not see her and ranks close up; she still sees her rank.
    client.patch("/api/v1/me/profile", json={"show_on_leaderboard": False}, headers=bearer(alice))
    others = client.get("/api/v1/ctf/leaderboard", headers=bearer(carol)).get_json()["data"]
    assert [(e["name"], e["rank"]) for e in others["entries"]] == [("Bob", 1), ("Carol", 2)]
    mine = client.get("/api/v1/ctf/leaderboard", headers=bearer(alice)).get_json()["data"]
    assert mine["me"]["hidden"] is True and mine["me"]["rank"] == 2
    assert "Alice" not in [e["name"] for e in mine["entries"]]


def test_flag_submissions_are_rate_limited_per_user(tmp_path):
    app = create_app("testing", {"RATELIMIT_ENABLED": True, "UPLOAD_FOLDER": str(tmp_path)})
    with app.app_context():
        db.create_all()
        try:
            from app.seed.sample_content import seed

            seed(make_user(email="instructor@example.com", roles=("instructor",)))
            client = app.test_client()
            alice = student(client, "alice@example.com")
            codes = [submit(client, alice, B64, f"CA{{{i}}}").status_code for i in range(11)]
            assert codes[:10] == [200] * 10 and codes[10] == 429
            bob = student(client, "bob@example.com")  # same IP, different user: not blocked
            assert submit(client, bob, B64, "CA{x}").status_code == 200
        finally:
            db.session.remove()
            db.drop_all()
            db.engine.dispose()  # close the connections: PostgreSQL allows 100


def test_dashboard_shows_ctf_progress(client, seeded):
    token = student(client)
    submit(client, token, B64, flag_for(B64))
    ctf = client.get("/api/v1/me/dashboard", headers=bearer(token)).get_json()["data"]["dashboard"]["ctf"]
    assert ctf["points"] == 50 and ctf["solved"] == 1 and ctf["rank"] == 1
    assert ctf["recent"][0]["slug"] == B64
