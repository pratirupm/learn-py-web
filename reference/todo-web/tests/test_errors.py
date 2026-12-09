from __future__ import annotations

import logging

from sqlalchemy.exc import OperationalError


def test_unhandled_error_is_generic_and_has_a_request_id(app, client, caplog) -> None:
    @app.get("/boom")
    def boom() -> str:
        raise RuntimeError("secret detail")

    with caplog.at_level(logging.ERROR):
        response = client.get("/boom")

    assert response.status_code == 500
    assert "Something went wrong." in response.text
    assert "secret detail" not in response.text
    assert response.headers["X-Request-ID"] in response.text


def test_database_busy_is_503(app, client) -> None:
    @app.get("/busy")
    def busy() -> str:
        raise OperationalError("SELECT 1", {}, Exception("database is locked"))

    response = client.get("/busy")

    assert response.status_code == 503
    assert response.headers["Retry-After"] == "1"
    assert "database is busy" in response.text


def test_method_not_allowed_keeps_allow_header(client) -> None:
    response = client.get("/todos")

    assert response.status_code == 405
    assert response.headers["Allow"]
