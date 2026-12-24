"""
FILE: app/services/health_service.py

PURPOSE:
    Checks whether the database answers. api/health/routes.py uses it for
    /health and /health/db; the pill in the web page header shows the result.
"""
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db


def check_database_connection() -> dict:
    """Execute a lightweight SELECT 1 probe against the configured database.

    The session is always removed in a ``finally`` block so the pooled
    connection is released even when the probe raises (health checks run
    frequently and must not leak open transactions).
    """
    dialect = db.engine.dialect.name
    try:
        db.session.execute(text("SELECT 1"))
        connected, status, message = True, "connected", "Database connection verified."
    except SQLAlchemyError as exc:
        connected, status, message = (
            False,
            "unavailable",
            f"Database unreachable: {exc.__class__.__name__}",
        )
    finally:
        db.session.remove()
    return {
        "connected": connected,
        "status": status,
        "dialect": dialect,
        "message": message,
    }
