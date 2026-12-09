from __future__ import annotations

import json
import logging

from todo_web.log import JsonFormatter, RedactingFilter, configure


def test_json_formatter_includes_extra_fields() -> None:
    record = logging.LogRecord(
        "todo_web",
        logging.INFO,
        __file__,
        1,
        "request",
        (),
        None,
    )
    record.request_id = "abc123"
    record.method = "GET"
    record.path = "/"
    record.status = 200

    payload = json.loads(JsonFormatter().format(record))

    assert payload["message"] == "request"
    assert payload["request_id"] == "abc123"
    assert payload["status"] == 200


def test_redacting_filter_masks_sensitive_messages() -> None:
    record = logging.LogRecord(
        "todo_web",
        logging.INFO,
        __file__,
        1,
        "password=%s",
        ("hunter2",),
        None,
    )

    assert RedactingFilter().filter(record) is True
    assert record.getMessage() == "[redacted]"


def test_json_configuration_changes_the_root_handler(settings) -> None:
    configure(settings.model_copy(update={"log_format": "json"}))

    root = logging.getLogger()
    assert root.handlers
    assert isinstance(root.handlers[0].formatter, JsonFormatter)

    configure(settings)


def test_request_log_has_a_request_id(client, caplog) -> None:
    with caplog.at_level(logging.INFO, logger="todo_web"):
        response = client.get("/health")

    assert response.headers["X-Request-ID"]
    assert any(record.message == "request" for record in caplog.records)
