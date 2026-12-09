from __future__ import annotations

import logging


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
