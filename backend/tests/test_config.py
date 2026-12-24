"""Production must refuse to start with weak or default secrets."""
import pytest

from app import create_app

STRONG = "x" * 48


def test_production_rejects_default_secrets():
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app("production", {"SECRET_KEY": "dev-only-unsafe-secret-change-me", "SQLALCHEMY_DATABASE_URI": "sqlite://"})


def test_production_rejects_short_jwt_secret():
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        create_app("production", {"SECRET_KEY": STRONG, "JWT_SECRET_KEY": "short", "SQLALCHEMY_DATABASE_URI": "sqlite://"})


def test_production_accepts_strong_config():
    app = create_app("production", {"SECRET_KEY": STRONG, "JWT_SECRET_KEY": STRONG + "y", "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    assert app.config["COOKIE_SECURE"] is True


def test_unknown_environment_is_refused():
    """A typo must not silently start the development configuration."""
    with pytest.raises(RuntimeError, match="FLASK_ENV"):
        create_app("prod")


def test_production_sends_hsts():
    app = create_app("production", {"SECRET_KEY": STRONG, "JWT_SECRET_KEY": STRONG + "y", "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    assert "max-age" in app.test_client().get("/api/v1").headers["Strict-Transport-Security"]
