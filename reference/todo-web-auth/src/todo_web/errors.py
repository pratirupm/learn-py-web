"""Application errors and their HTTP responses."""

from __future__ import annotations

import logging

from flask import Flask, Response, g
from sqlalchemy.exc import OperationalError

from .components.layout import error_page

log = logging.getLogger(__name__)


class AppError(Exception):
    status_code = 500
    message = "Something went wrong."

    def __init__(
        self, message: str | None = None, status_code: int | None = None
    ) -> None:
        if message is not None:
            self.message = message
        if status_code is not None:
            self.status_code = status_code
        super().__init__(self.message)


class BadRequest(AppError):
    status_code = 400
    message = "Bad request."


class Forbidden(AppError):
    status_code = 403
    message = "Forbidden."


class NotFound(AppError):
    status_code = 404
    message = "not found"


class RateLimited(AppError):
    status_code = 429
    message = "Too many requests."

    def __init__(self, retry_after: int) -> None:
        self.retry_after = retry_after
        super().__init__(self.message, 429)


def _response(status: int, message: str) -> Response:
    request_id = getattr(g, "request_id", None)
    return Response(
        str(error_page(status, message, request_id=request_id)),
        status=status,
        mimetype="text/html",
    )


def _extra() -> dict[str, object]:
    return {"request_id": getattr(g, "request_id", None)}


def register(app: Flask) -> None:
    @app.errorhandler(AppError)
    def handle_app_error(error: AppError) -> Response:
        if error.status_code in {403, 429}:
            log.warning(
                "security event", extra={**_extra(), "status": error.status_code}
            )
        response = _response(error.status_code, error.message)
        if isinstance(error, RateLimited):
            response.headers["Retry-After"] = str(error.retry_after)
        return response

    @app.errorhandler(400)
    def handle_bad_request(_error: Exception) -> Response:
        return _response(400, "Bad request.")

    @app.errorhandler(403)
    def handle_forbidden(_error: Exception) -> Response:
        return _response(403, "Forbidden.")

    @app.errorhandler(404)
    def handle_not_found(_error: Exception) -> Response:
        return _response(404, "not found")

    @app.errorhandler(405)
    def handle_method_not_allowed(error: Exception) -> Response:
        response = _response(405, "method not allowed")
        valid_methods = getattr(error, "valid_methods", None)
        if valid_methods:
            response.headers["Allow"] = ", ".join(valid_methods)
        return response

    @app.errorhandler(413)
    def handle_too_large(_error: Exception) -> Response:
        return _response(413, "Request is too large.")

    @app.errorhandler(OperationalError)
    def handle_database_busy(error: OperationalError) -> Response:
        message = str(error).lower()
        if "locked" not in message and "busy" not in message:
            log.error("database error", extra=_extra())
            return _response(500, "Something went wrong.")
        log.warning("database busy", extra=_extra())
        response = _response(503, "The database is busy. Try again.")
        response.headers["Retry-After"] = "1"
        return response

    @app.errorhandler(500)
    def handle_server_error(_error: Exception) -> Response:
        log.exception("unhandled server error", extra=_extra())
        return _response(500, "Something went wrong.")
