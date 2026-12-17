from datetime import datetime, timezone

from flask import Blueprint, current_app, jsonify

from app.services.health_service import check_database_connection

health_bp = Blueprint("health", __name__, url_prefix="/health")


@health_bp.get("")
def get_health():
    """Liveness check plus honest non-blocking database connectivity status."""
    db_status = check_database_connection()
    return (
        jsonify(
            {
                "status": "ok",
                "service": "cyberarena-api",
                "version": current_app.config.get("API_VERSION", "v1"),
                "environment": current_app.config.get("ENV_NAME", "development"),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "database": db_status,
            }
        ),
        200,
    )


@health_bp.get("/db")
def get_database_health():
    """Strict readiness probe requiring a live database connection."""
    db_status = check_database_connection()
    status_code = 200 if db_status["connected"] else 503
    return (
        jsonify(
            {
                "status": "ok" if db_status["connected"] else "degraded",
                "database": db_status,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        ),
        status_code,
    )
