"""Application errors and their HTTP responses."""

from __future__ import annotations

import logging

from flask import Flask, Response, g
from sqlalchemy.exc import OperationalError

from .components.layout import error_page

log = logging.getLogger(__name__)


class AppError(Exception):
    """An expected error with a safe, public message."""

    status_code = 500
    message = "Something went wrong."

    def __init__(
        self, status_code: int | None = None, message: str | None = None
    ) -> None:
        if status_code is not None:
            self.status_code = status_code
        if message is not None:
            self.message = message
        super().__init__(self.message)


class NotFound(AppError):
    status_code = 404
    message = "not found"


def _extra() -> dict[str, object]:
    return {"request_id": getattr(g, "request_id", None)}


def _response(status: int, message: str) -> tuple[Response, int]:
    request_id = getattr(g, "request_id", None)
    return (
        Response(
            str(error_page(status, message, request_id=request_id)),
            status=status,
            mimetype="text/html",
        ),
        status,
    )


def register(app: Flask) -> None:
    """Install the app's error handlers."""

    @app.errorhandler(AppError)
    def handle_app_error(error: AppError) -> tuple[Response, int]:
        return _response(error.status_code, error.message)

    @app.errorhandler(400)
    def handle_bad_request(_error: Exception) -> tuple[Response, int]:
        return _response(400, "Bad request.")

    @app.errorhandler(404)
    def handle_not_found(_error: Exception) -> tuple[Response, int]:
        return _response(404, "not found")

    @app.errorhandler(405)
    def handle_method_not_allowed(error: Exception) -> tuple[Response, int]:
        response, status = _response(405, "method not allowed")
        valid_methods = getattr(error, "valid_methods", None)
        if valid_methods:
            response.headers["Allow"] = ", ".join(valid_methods)
        return response, status

    @app.errorhandler(413)
    def handle_too_large(_error: Exception) -> tuple[Response, int]:
        return _response(413, "Request is too large.")

    @app.errorhandler(OperationalError)
    def handle_database_busy(error: OperationalError) -> tuple[Response, int]:
        message = str(error).lower()
        if "locked" not in message and "busy" not in message:
            log.error("database error", extra=_extra())
            return _response(500, "Something went wrong.")
        log.warning("database busy", extra=_extra())
        response, status = _response(503, "The database is busy. Try again.")
        response.headers["Retry-After"] = "1"
        return response, status

    @app.errorhandler(500)
    def handle_server_error(_error: Exception) -> tuple[Response, int]:
        log.exception("unhandled server error", extra=_extra())
        return _response(500, "Something went wrong.")
