from __future__ import annotations

import json
import logging

from todo_web.log import JsonFormatter, RedactingFilter, configure


def test_json_formatter_includes_request_fields() -> None:
    record = logging.LogRecord(
        "todo_web", logging.INFO, __file__, 1, "request", (), None
    )
    record.request_id = "abc123"
    record.method = "GET"
    record.path = "/login"
    record.status = 200

    payload = json.loads(JsonFormatter().format(record))

    assert payload["request_id"] == "abc123"
    assert payload["path"] == "/login"


def test_redacting_filter_masks_tokens() -> None:
    record = logging.LogRecord(
        "todo_web", logging.INFO, __file__, 1, "token=%s", ("x",), None
    )

    assert RedactingFilter().filter(record)
    assert record.getMessage() == "[redacted]"


def test_configure_json(settings) -> None:
    configure(settings.model_copy(update={"log_format": "json"}))

    root = logging.getLogger()
    assert isinstance(root.handlers[0].formatter, JsonFormatter)
    configure(settings)


def test_request_log_has_id(client, caplog) -> None:
    with caplog.at_level(logging.INFO, logger="todo_web"):
        response = client.get("/login")

    assert response.headers["X-Request-ID"]
    assert any(record.message == "request" for record in caplog.records)
