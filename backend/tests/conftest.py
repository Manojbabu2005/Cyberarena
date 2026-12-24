"""
FILE: tests/conftest.py

PURPOSE:
    Shared pytest fixtures and helpers. Each test gets a brand-new app with
    an empty in-memory SQLite database, so tests never affect each other.
    Set TEST_DATABASE_URL to run them on PostgreSQL instead.

HELPERS:
    make_user(...)   insert a user directly (fast setup for RBAC tests)
    login(...)       call /auth/login and return the access token
    bearer(token)    Authorization header dict
    csrf(client)     X-CSRF-Token header copied from the csrf cookie
    outbox(app)      e-mails captured by the "memory" mail backend
"""
import os

import pytest
from sqlalchemy.engine import make_url

from app import create_app
from app.extensions import db
from app.models import Profile, Role, User
from werkzeug.security import generate_password_hash
from app.utils.time import utcnow

PASSWORD = "Str0ngPassw0rd"


def quick_hash(password):
    """Real hashing (scrypt) is slow on purpose. Users made by make_user() do not
    need it; registration and password tests go through the API and still use it."""
    return generate_password_hash(password, method="pbkdf2:sha256:1")


# Every test drops all tables at the end. Never let that happen to real data.
_url = make_url(os.getenv("TEST_DATABASE_URL") or "sqlite:///:memory:")
if _url.get_backend_name() != "sqlite" and "test" not in (_url.database or ""):
    raise RuntimeError("TEST_DATABASE_URL must point to a database with 'test' in its name: the tests delete all tables.")


@pytest.fixture()
def app(tmp_path):
    application = create_app("testing", {"UPLOAD_FOLDER": str(tmp_path / "uploads")})
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()
        db.engine.dispose()  # close the connections: PostgreSQL allows 100


@pytest.fixture()
def client(app):
    return app.test_client()


def make_user(email="student@example.com", roles=("student",), password=PASSWORD, verified=True, active=True, name="Test User"):
    user = User(
        email=email,
        full_name=name,
        password_hash=quick_hash(password),
        is_active=active,
        email_verified_at=utcnow() if verified else None,
        profile=Profile(skills=[]),
    )
    user.roles = [Role.get_or_create(r) for r in roles]
    db.session.add(user)
    db.session.commit()
    return user


def login(client, email="student@example.com", password=PASSWORD, remember=False):
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password, "remember": remember})
    assert response.status_code == 200, response.get_json()
    return response.get_json()["data"]["access_token"]


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def csrf(client):
    cookie = client.get_cookie("ca_csrf")
    return {"X-CSRF-Token": cookie.value if cookie else ""}


def refresh_cookie(client):
    return client.get_cookie("ca_refresh", path="/api/v1/auth")


def outbox(app):
    return app.extensions.get("mail_outbox", [])


@pytest.fixture()
def seeded(app):
    """Sample curriculum owned by instructor@example.com (2 courses, 1 path)."""
    from app.seed.sample_content import seed

    instructor = make_user(email="instructor@example.com", roles=("instructor",), name="Ivy Instructor")
    seed(instructor)
    return instructor


def get_course(slug):
    from app.models import Course

    return db.session.execute(db.select(Course).filter_by(slug=slug)).unique().scalar_one()
