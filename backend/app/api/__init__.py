from flask import Blueprint, jsonify

from app.api.health import health_bp

api_v1_bp = Blueprint("api_v1", __name__, url_prefix="/api/v1")
api_v1_bp.register_blueprint(health_bp)


@api_v1_bp.get("")
def get_api_index():
    """API v1 discovery endpoint describing currently implemented foundation modules."""
    return (
        jsonify(
            {
                "name": "CyberArena API",
                "version": "v1",
                "phase": "foundation",
                "endpoints": {
                    "health": "/api/v1/health",
                    "database_health": "/api/v1/health/db",
                },
                "planned_modules": [
                    "auth",
                    "users",
                    "courses",
                    "learning_paths",
                    "labs",
                    "ctf",
                    "analytics",
                ],
            }
        ),
        200,
    )
