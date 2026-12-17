import os

from flask import Flask

from app.api import api_v1_bp
from app.config import CONFIG_BY_NAME
from app.errors import register_error_handlers
from app.extensions import cors, db, jwt, migrate


def create_app(config_name: str | None = None) -> Flask:
    """Flask application factory."""
    selected_env = config_name or os.getenv("FLASK_ENV", "development")
    config_cls = CONFIG_BY_NAME.get(selected_env, CONFIG_BY_NAME["development"])

    app = Flask(__name__)
    app.config.from_object(config_cls)

    # Initialize core extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=False,
    )

    # Register blueprints and JSON error handlers
    app.register_blueprint(api_v1_bp)
    register_error_handlers(app)

    # Ensure models are imported for SQLAlchemy metadata discovery
    from app import models  # noqa: F401

    return app
