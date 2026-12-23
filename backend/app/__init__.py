"""
FILE: app/__init__.py

PURPOSE:
    ``create_app()`` — the application factory. It builds a configured Flask
    app: loads config, validates it, initialises extensions, registers JWT
    callbacks, blueprints, error handlers, security headers and CLI commands.

WHY A FACTORY:
    Tests call create_app("testing") to get a fresh, isolated app each time;
    run.py calls create_app() for development. No global app object exists,
    which avoids circular imports and hidden shared state.

EXECUTION FLOW:
    run.py -> create_app() -> Flask app -> app.run()
    pytest  -> tests/conftest.py -> create_app("testing", overrides)
"""
import os

from flask import Flask

from app.config import CONFIG_BY_NAME, validate_config
from app.errors import register_error_handlers
from app.extensions import cors, db, jwt, limiter, migrate, sock


def create_app(config_name: str | None = None, overrides: dict | None = None) -> Flask:
    selected_env = config_name or os.getenv("FLASK_ENV", "development")
    config_cls = CONFIG_BY_NAME.get(selected_env, CONFIG_BY_NAME["development"])

    app = Flask(__name__)
    app.config.from_object(config_cls)
    if overrides:
        app.config.update(overrides)
    validate_config(app.config)
    if not app.config.get("UPLOAD_FOLDER"):
        app.config["UPLOAD_FOLDER"] = os.path.join(app.instance_path, "uploads")

    # Models must be imported before Migrate/create_all inspect the metadata.
    from app import models  # noqa: F401

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    limiter.init_app(app)
    # WebSockets are not covered by CORS, so the same allow-list is applied here.
    app.config["SOCK_SERVER_OPTIONS"] = {**app.config["SOCK_SERVER_OPTIONS"], "cors_allowed_origins": app.config["CORS_ORIGINS"]}
    sock.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=True,
        allow_headers=["Content-Type", "Authorization", app.config["CSRF_HEADER_NAME"]],
    )

    from app.security.jwt_callbacks import register_jwt_callbacks

    register_jwt_callbacks(jwt)

    from app.api import api_v1_bp

    app.register_blueprint(api_v1_bp)
    register_error_handlers(app)

    @app.after_request
    def _security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        return response

    from app.cli import register_cli

    register_cli(app)
    return app
