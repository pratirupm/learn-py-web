"""Small logging seam: text or JSON, request ids, and redaction."""

from __future__ import annotations

import json
import logging
import re
import time
import uuid
from typing import Any

from flask import Flask, Response, g, request

SENSITIVE = re.compile(
    r"(password|passwd|secret|token|cookie|authorization)", re.IGNORECASE
)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%SZ"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key in ("request_id", "method", "path", "status", "duration_ms", "user_id"):
            value = getattr(record, key, None)
            if value is not None:
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, separators=(",", ":"))


class RequestContextFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if not getattr(record, "request_id", None):
            try:
                record.request_id = getattr(g, "request_id", "-")
            except RuntimeError:
                record.request_id = "-"
        return True


class RedactingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if SENSITIVE.search(record.getMessage()):
            record.msg = "[redacted]"
            record.args = ()
        if record.exc_info:
            text = logging.Formatter().formatException(record.exc_info)
            if SENSITIVE.search(text):
                record.exc_info = None
                record.exc_text = "[redacted]"
        return True


def configure(settings: Any) -> None:
    handler = logging.StreamHandler()
    if getattr(settings, "log_format", "text") == "json":
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s %(levelname)s %(name)s [%(request_id)s] %(message)s"
            )
        )
    handler.addFilter(RequestContextFilter())
    handler.addFilter(RedactingFilter())

    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(getattr(logging, str(settings.log_level).upper(), logging.INFO))


def install_request_logging(app: Flask) -> None:
    log = logging.getLogger("todo_web")

    @app.before_request
    def start_request() -> None:
        g.request_id = uuid.uuid4().hex[:12]
        g.request_started = time.perf_counter()

    @app.after_request
    def finish_request(response: Response) -> Response:
        request_id = getattr(g, "request_id", uuid.uuid4().hex[:12])
        started = getattr(g, "request_started", time.perf_counter())
        response.headers["X-Request-ID"] = request_id

        if not request.path.startswith("/static/"):
            response.headers["Cache-Control"] = "no-store"
            log.info(
                "request",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.path,
                    "status": response.status_code,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                },
            )
        return response
