"""
FILE: app/api/health.py

PURPOSE:
    Liveness (/health) and readiness (/health/db) probes.
    /health always answers 200 while the process is up and *reports* the DB
    state; /health/db answers 503 when PostgreSQL is unreachable.

USED BY:
    frontend/src/services/healthService.js (header status indicator), ops tooling.
"""
from datetime import datetime, timezone

from flask import Blueprint, current_app

from app.services.health_service import check_database_connection
from app.utils.responses import failure, success

health_bp = Blueprint("health", __name__, url_prefix="/health")


@health_bp.get("")
def get_health():
    db_status = check_database_connection()
    return success(
        {
            "status": "ok",
            "service": "cyberarena-api",
            "version": current_app.config.get("API_VERSION", "v1"),
            "environment": current_app.config.get("ENV_NAME", "development"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "database": db_status,
        },
        "Service is running.",
    )


@health_bp.get("/db")
def get_database_health():
    db_status = check_database_connection()
    if not db_status["connected"]:
        return failure("Database unavailable.", "database_unavailable", 503, {"database": db_status})
    return success({"status": "ok", "database": db_status}, "Database connection verified.")
