"""Small logging seam: text or JSON, request ids, and redaction."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from flask import g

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
