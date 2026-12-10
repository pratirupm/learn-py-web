import logging

from todo_web.config import Settings
from todo_web.log import JsonFormatter, configure


def test_json_formatter_includes_extra_fields() -> None:
    formatter = JsonFormatter()
    record = logging.LogRecord("todo_web.request", logging.INFO, __file__, 1, "request", (), None)
    record.request_id = "abc"
    record.status = 200
    payload = formatter.format(record)
    assert '"request_id":"abc"' in payload
    assert '"status":200' in payload
    assert '"event":"request"' in payload


def test_configure_json_and_text() -> None:
    configure(Settings(app_env="test", log_format="json", log_level="DEBUG"))
    assert logging.getLogger().level == logging.DEBUG
    configure(Settings(app_env="test", log_format="text"))
    assert logging.getLogger().level == logging.INFO


def test_reset_path_is_redacted() -> None:
    from todo_web.log import _log_path

    assert _log_path("/reset-password/super-secret-token") == "/reset-password/[redacted]"
    assert _log_path("/tasks") == "/tasks"
