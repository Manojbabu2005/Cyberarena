"""
FILE: tests/test_security.py

PURPOSE:
    Security rules checked against EVERY route of the application, taken from
    the URL map. A new endpoint without authentication or role check makes
    these tests fail, even if nobody wrote a test for it.

IF A TEST FAILS FOR YOUR NEW ROUTE:
    Add @auth_required or @roles_required. Extend PUBLIC only when anonymous
    visitors are really meant to use the endpoint.
"""
import base64
import json
import re

import pytest

from app import create_app
from app.extensions import db
from tests.conftest import bearer, login, make_user

# Reachable without an access token, on purpose.
PUBLIC = {
    "api_v1.get_api_index", "api_v1.health.get_health", "api_v1.health.get_database_health",
    "api_v1.auth.register", "api_v1.auth.verify_email", "api_v1.auth.resend_verification", "api_v1.auth.login",
    "api_v1.auth.forgot_password", "api_v1.auth.reset_password",
    "api_v1.auth.refresh", "api_v1.auth.logout",  # cookie + CSRF header instead of a token
    "api_v1.catalog.categories", "api_v1.catalog.courses", "api_v1.catalog.course", "api_v1.catalog.paths", "api_v1.catalog.path",
    "api_v1.catalog.stats", "api_v1.contact.send_message",
    "api_v1.gamification.verify_certificate", "api_v1.media.avatar", "api_v1.media.content_file",
    "api_v1.labs.terminal",  # WebSocket: authenticated by a single-use ticket (test_lab_terminal.py)
}
STAFF_PREFIXES = ("/api/v1/admin", "/api/v1/manage", "/api/v1/analytics")
ADMIN_ONLY = re.compile(
    r"^/api/v1/(admin/|analytics/admin/|manage/(achievements|certificates|categories|lab-sessions|learning-paths)"
    r"|manage/(courses|challenges|labs)/<[^>]+>/(review|unpublish)$)")


def routes(app):
    for rule in app.url_map.iter_rules():
        url = re.sub(r"<(?:(\w+):)?\w+>", lambda m: "1" if m.group(1) == "int" else "unknown", rule.rule)
        for method in sorted(rule.methods - {"HEAD", "OPTIONS"}):
            yield rule, method, url


@pytest.fixture()
def people(client):
    make_user()
    make_user("teacher@example.com", ("instructor",))
    make_user("admin@example.com", ("admin",))
    return {"student": login(client), "instructor": login(client, "teacher@example.com"), "admin": login(client, "admin@example.com")}


def test_every_route_needs_a_login_unless_listed(app, client):
    seen = {rule.endpoint for rule, _, _ in routes(app)}
    assert PUBLIC <= seen, "remove endpoints that no longer exist from PUBLIC"
    wrong = [(m, u) for rule, m, u in routes(app)
             if rule.endpoint not in PUBLIC and client.open(u, method=m, json={}).status_code != 401]
    assert wrong == []


def test_students_cannot_reach_any_staff_route(app, client, people):
    checked = [(m, u, client.open(u, method=m, json={}, headers=bearer(people["student"])).status_code)
               for _, m, u in routes(app) if u.startswith(STAFF_PREFIXES)]
    assert len(checked) > 60
    assert [c for c in checked if c[2] != 403] == []


def test_instructors_cannot_reach_any_admin_route(app, client, people):
    checked = [(m, u, client.open(u, method=m, json={}, headers=bearer(people["instructor"])).status_code)
               for rule, m, u in routes(app) if ADMIN_ONLY.match(rule.rule)]
    assert len(checked) > 25
    assert [c for c in checked if c[2] != 403] == []


@pytest.mark.parametrize("body", ['[]', '[1, 2]', '"text"', '42', 'null', '{', '{"unexpected": {"$ne": null}}', '\x00\xff'])
def test_malformed_bodies_never_crash(app, client, people, body):
    crashed = []
    for rule, method, url in routes(app):
        if method == "GET" or rule.endpoint in {"api_v1.auth.logout"}:
            continue
        for role in ("student", "admin"):
            r = client.open(url, method=method, data=body, content_type="application/json", headers=bearer(people[role]))
            if r.status_code >= 500 or r.get_json(silent=True) is None:
                crashed.append((role, method, url, r.status_code))
    assert crashed == []


@pytest.mark.parametrize("query", [
    "page=-1&per_page=0&days=-5&limit=-1", "page=abc&per_page=1e9&days=x&limit=x", "page=99999999999999999999&days=99999999999",
    "search=%00&status=%00&category=%00", "search=%27%20OR%201%3D1--&status=%27&category=%27;DROP%20TABLE%20users",
    "utc_offset_minutes=999999999999&period=%00&difficulty=%00&action=%00&role=%00",
])
def test_strange_query_strings_never_crash(app, client, people, query):
    crashed = [(role, url, r.status_code) for rule, m, url in routes(app) if m == "GET" and rule.endpoint != "api_v1.labs.terminal"
               for role in ("student", "admin")
               if (r := client.get(f"{url}?{query}", headers=bearer(people[role]))).status_code >= 500]
    assert crashed == []


def test_nul_characters_are_refused_not_a_crash(client, people):
    """PostgreSQL cannot store them; SQLite can. Neither may answer 500."""
    nul = "a\x00b"
    student, admin = bearer(people["student"]), bearer(people["admin"])
    calls = [
        client.patch("/api/v1/me/profile", json={"bio": nul}, headers=student),
        client.post("/api/v1/auth/login", json={"email": f"{nul}@example.com", "password": nul}),
        client.post("/api/v1/auth/register", json={"full_name": nul, "email": "n@example.com", "password": "Str0ngPassw0rd"}),
        client.post("/api/v1/manage/announcements", json={"title": nul, "body": nul, "audience": "everyone"}, headers=admin),
        client.get("/api/v1/catalog/courses/a%00b"),
        client.get("/api/v1/certificates/a%00b"),
    ]
    assert [c.status_code for c in calls if c.status_code >= 500] == []
    assert client.get("/api/v1/me/profile", headers=student).status_code == 200  # the connection still works


def _segment(value):
    return base64.urlsafe_b64encode(json.dumps(value).encode()).rstrip(b"=").decode()


def test_forged_tokens_are_refused(client, people):
    header, payload, signature = people["student"].split(".")
    claims = json.loads(base64.urlsafe_b64decode(payload + "=="))
    forged = [
        f"{_segment({'alg': 'none', 'typ': 'JWT'})}.{payload}.",
        f"{header}.{_segment({**claims, 'sub': '3', 'roles': ['admin']})}.{signature}",
        f"{header}.{payload}.{'A' * len(signature)}",
        "x.y.z",
    ]
    for token in forged:
        assert client.get("/api/v1/auth/me", headers=bearer(token)).status_code in (401, 422)


def test_roles_come_from_the_database_not_the_token(app, client, people):
    """Even a correctly signed token cannot claim a role the account does not have."""
    from flask_jwt_extended import create_access_token

    token = create_access_token(identity="1", additional_claims={"tv": 0, "roles": ["admin"]})
    status = client.get("/api/v1/admin/users", headers=bearer(token)).status_code
    assert status in (401, 403)


def test_foreign_origins_get_no_cors_permission(client):
    path = "/api/v1/auth/refresh"
    preflight = {"Access-Control-Request-Method": "POST"}
    good = client.options(path, headers={"Origin": "http://localhost:5173", **preflight})
    assert good.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"
    for origin in ("https://evil.example", "http://localhost:5173.evil.example", "null"):
        assert "Access-Control-Allow-Origin" not in client.options(path, headers={"Origin": origin, **preflight}).headers


def test_security_headers(client, people):
    r = client.get("/api/v1/auth/me", headers=bearer(people["student"]))
    assert r.headers["Content-Security-Policy"].startswith("default-src 'none'")
    assert r.headers["X-Content-Type-Options"] == "nosniff" and r.headers["Cache-Control"] == "no-store"
    assert client.get("/api/v1/me/dashboard", headers=bearer(people["student"])).headers["Cache-Control"] == "no-store"


def test_unexpected_errors_reveal_nothing(app, client, people, monkeypatch):
    def boom(*_args, **_kwargs):
        raise RuntimeError("secret database password")

    monkeypatch.setattr("app.services.dashboard_service.student_dashboard", boom, raising=False)
    monkeypatch.setattr("app.api.account.routes.dashboard_service", type("D", (), {"__getattr__": lambda s, n: boom})())
    r = client.get("/api/v1/me/dashboard", headers=bearer(people["student"]))
    assert r.status_code == 500 and r.get_json()["error"]["code"] == "internal_server_error"
    assert "secret" not in r.get_data(as_text=True)


def test_login_failures_are_limited_per_account_across_addresses():
    app = create_app("testing", {"RATELIMIT_ENABLED": True})
    with app.app_context():
        db.create_all()
        make_user()
        client = app.test_client()

        def attempt(ip, email="student@example.com", password="Wrong12345"):
            return client.post("/api/v1/auth/login", json={"email": email, "password": password},
                               environ_overrides={"REMOTE_ADDR": ip}).status_code

        assert [attempt(f"10.0.0.{i}") for i in range(10)] == [401] * 10
        assert attempt("10.0.1.1") == 429
        assert attempt("10.0.1.2", " STUDENT@example.com ") == 429  # same account, other spelling
        assert attempt("10.0.1.3", "other@example.com") == 401      # other accounts are not affected
        db.session.remove()
        db.drop_all()
        db.engine.dispose()  # close the connections: PostgreSQL allows 100


def test_successful_logins_do_not_count_as_failures():
    app = create_app("testing", {"RATELIMIT_ENABLED": True})
    with app.app_context():
        db.create_all()
        make_user()
        client = app.test_client()
        for i in range(12):
            r = client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "Str0ngPassw0rd"},
                            environ_overrides={"REMOTE_ADDR": f"10.0.0.{i}"})
            assert r.status_code == 200
        db.session.remove()
        db.drop_all()
        db.engine.dispose()  # close the connections: PostgreSQL allows 100


def test_default_limit_covers_routes_without_their_own():
    app = create_app("testing", {"RATELIMIT_ENABLED": True, "RATELIMIT_DEFAULT": "3 per minute"})
    with app.app_context():
        client = app.test_client()
        assert [client.get("/api/v1").status_code for _ in range(4)] == [200, 200, 200, 429]
