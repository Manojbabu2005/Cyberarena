"""
FILE: app/utils/time.py

PURPOSE:
    One place for "what time is it?" and for making datetimes comparable.

WHY IT EXISTS:
    PostgreSQL returns timezone-aware datetimes, but SQLite (used by the test
    suite) returns *naive* ones even for ``DateTime(timezone=True)`` columns.
    Python refuses to compare aware and naive datetimes, so every expiry check
    goes through ``as_utc`` to be safe on both databases.

USED BY:
    models (default timestamps), services/token_service.py, services/auth_service.py.

CONCEPTS:
    Timezone-aware datetimes, UTC as the single storage timezone.
"""
from datetime import datetime, timezone


def utcnow() -> datetime:
    """Current time as a timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def as_utc(value: datetime | None) -> datetime | None:
    """Treat a naive datetime as UTC; leave aware datetimes untouched."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def iso(value: datetime | None) -> str | None:
    """ISO-8601 string that always carries the UTC offset (JS parses it correctly)."""
    value = as_utc(value)
    return value.isoformat() if value else None
