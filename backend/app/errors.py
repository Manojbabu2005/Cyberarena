"""
FILE: app/errors.py

PURPOSE:
    Defines ``ApiError`` (the exception services raise for expected failures)
    and registers handlers that turn every error into the standard JSON
    failure envelope from app/utils/responses.py.

WHY IT EXISTS:
    Services should not build HTTP responses. They raise
    ``ApiError(403, "forbidden", "...")`` and this module translates it.
    It also guarantees that unexpected exceptions never leak stack traces or
    SQL to the client (spec Part 12: error-message sanitisation).

USED BY:
    app/__init__.py (register_error_handlers), all services and routes.

DEPENDS ON:
    marshmallow (ValidationError), werkzeug (HTTPException), utils/responses.py.

EXECUTION FLOW:
    route/service raises -> Flask finds the matching @errorhandler ->
    handler returns failure(...) JSON with the right status code.
"""
from flask import Flask
from marshmallow import ValidationError
from sqlalchemy.exc import DataError
from werkzeug.exceptions import HTTPException

from app.extensions import db
from app.utils.responses import failure


class ApiError(Exception):
    """An expected, client-facing error with a stable machine-readable code."""

    def __init__(self, status: int, code: str, message: str, details=None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ApiError)
    def handle_api_error(exc: ApiError):
        return failure(exc.message, exc.code, exc.status, exc.details)

    @app.errorhandler(ValidationError)
    def handle_validation_error(exc: ValidationError):
        return failure("Validation failed.", "validation_error", 422, exc.messages)

    @app.errorhandler(DataError)
    def handle_data_error(exc: DataError):
        # PostgreSQL refuses the value itself, e.g. a NUL character in a text. The client's mistake, not a crash.
        db.session.rollback()
        return failure("The request contains a value that cannot be stored.", "invalid_value", 400)

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):
        code = exc.name.lower().replace(" ", "_")
        return failure(exc.description or exc.name, code, exc.code or 500)

    @app.errorhandler(Exception)
    def handle_unexpected_exception(exc: Exception):
        app.logger.exception("Unhandled server exception: %s", exc)
        return failure("An unexpected internal error occurred.", "internal_server_error", 500)
