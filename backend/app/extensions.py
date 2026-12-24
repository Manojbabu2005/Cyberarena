"""
FILE: app/extensions.py

PURPOSE:
    Creates the Flask extension objects *without* binding them to an app.

WHY IT EXISTS:
    The application-factory pattern: extensions are created once here, then
    ``init_app(app)`` is called inside create_app(). This avoids circular
    imports (models import ``db`` from here, not from app/__init__.py) and lets
    tests create many independent app instances.

USED BY:
    app/__init__.py, every model (db), route modules (limiter decorators),
    security/jwt_callbacks.py (jwt).
"""
from flask import current_app
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_migrate import Migrate
from flask_sock import Sock
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()
cors = CORS()
jwt = JWTManager()
sock = Sock()  # WebSocket routes (lab terminal)
# Keyed by client IP. Behind a reverse proxy, configure werkzeug ProxyFix first,
# otherwise every request appears to come from the proxy.
# The default is a function because this one object outlives each app the tests create.
limiter = Limiter(key_func=get_remote_address, default_limits=[lambda: current_app.config["RATELIMIT_DEFAULT"]])
