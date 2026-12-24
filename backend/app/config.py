"""
FILE: app/config.py

PURPOSE:
    All configuration for the Flask backend, per environment
    (development / testing / production), read from environment variables
    (the repository-root ``.env`` file is loaded for local development).

WHY IT EXISTS:
    Secrets and machine-specific values must never be hard-coded or committed.
    One config module also documents every tunable security setting
    (token lifetimes, cookie flags, rate limits) in a single place.

USED BY:
    app/__init__.py (create_app selects a class from CONFIG_BY_NAME).

IMPORTANT BEFORE MODIFYING:
    * ``validate_config`` refuses to start production with default/weak secrets.
      Do not weaken it.
    * Changing cookie names/paths requires matching changes in
      frontend/src/services/apiClient.js.
"""
import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")

_INSECURE_MARKERS = ("dev-only", "replace-with", "change-me", "changeme")


def _parse_origins(raw_origins: str) -> list[str]:
    return [origin.strip() for origin in raw_origins.split(",") if origin.strip()]


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


class BaseConfig:
    """Shared configuration across environments."""

    APP_NAME = "CyberArena API"
    API_VERSION = "v1"
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-unsafe-secret-change-me")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-only-unsafe-jwt-secret-change-me")

    # --- Access tokens (JWT, sent in the Authorization header, kept in memory by the SPA)
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=15)

    # --- Refresh tokens (opaque random string, HttpOnly cookie, only a SHA-256 hash is stored)
    REFRESH_TOKEN_TTL_SESSION = timedelta(hours=12)   # "remember me" unticked
    REFRESH_TOKEN_TTL_REMEMBER = timedelta(days=14)   # "remember me" ticked
    REFRESH_REUSE_GRACE_SECONDS = 10                  # tolerate two tabs refreshing at once
    REFRESH_COOKIE_NAME = "ca_refresh"
    REFRESH_COOKIE_PATH = "/api/v1/auth"
    CSRF_COOKIE_NAME = "ca_csrf"
    CSRF_HEADER_NAME = "X-CSRF-Token"
    COOKIE_SECURE = _bool("COOKIE_SECURE", False)
    COOKIE_SAMESITE = "Strict"

    # --- One-time tokens
    EMAIL_VERIFICATION_TTL = timedelta(hours=24)
    PASSWORD_RESET_TTL = timedelta(minutes=30)
    REQUIRE_EMAIL_VERIFICATION = _bool("REQUIRE_EMAIL_VERIFICATION", True)

    # --- Mail: "console" logs messages, "memory" stores them (tests). No SMTP yet.
    MAIL_BACKEND = os.getenv("MAIL_BACKEND", "console")
    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

    # --- Rate limiting (Flask-Limiter). memory:// is single-process only; use Redis later.
    RATELIMIT_ENABLED = _bool("RATELIMIT_ENABLED", True)
    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_HEADERS_ENABLED = True
    # Applies per IP to every route without its own limit. Generous on purpose:
    # a whole classroom may share one address.
    RATELIMIT_DEFAULT = os.getenv("RATELIMIT_DEFAULT", "1200 per minute")

    MAX_CONTENT_LENGTH = 1 * 1024 * 1024  # 1 MB per request (JSON bodies and avatar uploads)
    # Where user uploads (avatars) are stored. Empty -> <instance folder>/uploads.
    # Never inside the source tree served by Vite, never committed (.gitignore).
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "")
    AVATAR_MAX_BYTES = 512 * 1024
    CONTENT_FILE_MAX_BYTES = 5 * 1024 * 1024  # lesson images and documents (staff only)

    # --- Virtual labs (Phase 6). docker | disabled ("fake" exists for tests only)
    LAB_RUNTIME = os.getenv("LAB_RUNTIME", "docker")
    # Marks the containers owned by this installation. Two backends that share
    # one Docker engine but not one database MUST use different values,
    # otherwise each removes the other's containers as orphans.
    LAB_INSTANCE_ID = os.getenv("LAB_INSTANCE_ID", "cyberarena-dev")
    LAB_MAX_CONCURRENT_SESSIONS = int(os.getenv("LAB_MAX_CONCURRENT_SESSIONS", "4"))
    LAB_IDLE_TIMEOUT_MINUTES = int(os.getenv("LAB_IDLE_TIMEOUT_MINUTES", "20"))
    LAB_SWEEP_SECONDS = int(os.getenv("LAB_SWEEP_SECONDS", "30"))
    LAB_TERMINAL_CHECK_SECONDS = 5
    SOCK_SERVER_OPTIONS = {"ping_interval": 25, "max_message_size": 65536}

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    # PostgreSQL only: connections kept open, and extra ones under load. The
    # server allows 100 in total by default, so lower these when several
    # backend processes share one database.
    DB_POOL_SIZE = int(os.getenv("DB_POOL_SIZE", "10"))
    DB_MAX_OVERFLOW = int(os.getenv("DB_MAX_OVERFLOW", "20"))

    CORS_ORIGINS = _parse_origins(
        os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    )


class DevelopmentConfig(BaseConfig):
    """Local development configuration targeting Dockerized PostgreSQL."""

    DEBUG = True
    ENV_NAME = "development"
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://cyberarena:cyberarena_local_dev_password@localhost:5432/cyberarena_dev",
    )


class TestingConfig(BaseConfig):
    """Isolated test configuration (in-memory SQLite, mail captured in memory)."""

    TESTING = True
    DEBUG = False
    ENV_NAME = "testing"
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
    MAIL_BACKEND = "memory"
    LAB_RUNTIME = "fake"
    LAB_INSTANCE_ID = "cyberarena-test"
    RATELIMIT_ENABLED = False


class ProductionConfig(BaseConfig):
    """Production configuration requiring explicit secrets and database URI."""

    DEBUG = False
    ENV_NAME = "production"
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "")
    COOKIE_SECURE = True
    # Labs start containers, so production has to opt in explicitly.
    LAB_RUNTIME = os.getenv("LAB_RUNTIME", "disabled")


CONFIG_BY_NAME = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def validate_config(config: dict) -> None:
    """Refuse to run production with missing or insecure settings."""
    if config.get("ENV_NAME") != "production":
        return
    problems = []
    for key in ("SECRET_KEY", "JWT_SECRET_KEY"):
        value = config.get(key) or ""
        if len(value) < 32 or any(marker in value.lower() for marker in _INSECURE_MARKERS):
            problems.append(f"{key} must be set to a random value of at least 32 characters")
    if not config.get("SQLALCHEMY_DATABASE_URI"):
        problems.append("DATABASE_URL must be set")
    if "*" in config.get("CORS_ORIGINS", []):
        problems.append("CORS_ORIGINS must not contain '*' when credentials are allowed")
    if not config.get("COOKIE_SECURE"):
        problems.append("COOKIE_SECURE must be true in production")
    if problems:
        raise RuntimeError("Insecure production configuration: " + "; ".join(problems))
