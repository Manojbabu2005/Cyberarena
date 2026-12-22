"""
FILE: app/api/__init__.py

PURPOSE:
    Creates the versioned parent blueprint ``/api/v1`` and nests every module
    blueprint under it (health, auth, admin, ...). Versioning lets a future
    /api/v2 change the contract without breaking existing clients.

ADDING A MODULE:
    1. Create app/api/<module>/routes.py with its own Blueprint.
    2. Import and register it below.
    3. Document it in docs/API_DOCUMENTATION.md.
"""
from flask import Blueprint

from app.api.account.routes import account_bp, media_bp
from app.api.admin.routes import admin_bp
from app.api.auth.routes import auth_bp
from app.api.catalog.routes import catalog_bp
from app.api.learning.routes import learning_bp
from app.api.manage.routes import manage_bp
from app.api.health import health_bp
from app.utils.responses import success

api_v1_bp = Blueprint("api_v1", __name__, url_prefix="/api/v1")
api_v1_bp.register_blueprint(health_bp)
api_v1_bp.register_blueprint(auth_bp)
api_v1_bp.register_blueprint(admin_bp)
api_v1_bp.register_blueprint(catalog_bp)
api_v1_bp.register_blueprint(learning_bp)
api_v1_bp.register_blueprint(manage_bp)
api_v1_bp.register_blueprint(account_bp)
api_v1_bp.register_blueprint(media_bp)


@api_v1_bp.get("")
def get_api_index():
    """API discovery endpoint listing implemented modules."""
    return success(
        {
            "name": "CyberArena API",
            "version": "v1",
            "phase": "student_dashboard",
            "modules": {
                "health": "/api/v1/health",
                "auth": "/api/v1/auth",
                "admin": "/api/v1/admin",
                "catalog": "/api/v1/catalog",
                "learning": "/api/v1/learning",
                "manage": "/api/v1/manage",
            },
            "planned_modules": ["labs", "challenges", "analytics"],
        },
        "CyberArena API v1",
    )
