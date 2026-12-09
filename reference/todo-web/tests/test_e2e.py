from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import httpx

from todo_web import create_app
from todo_web.config import Settings
from todo_web.db import Database

from .support import LiveServer


def test_health_over_a_socket(live: LiveServer) -> None:
    with live.client() as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.text == "ok"


def test_index_over_a_socket(live: LiveServer) -> None:
    with live.client() as client:
        response = client.get("/")

    assert response.status_code == 200
    assert "Nothing here yet." in response.text
    assert "<!doctype html>" in response.text


def test_create_and_redirect(live: LiveServer) -> None:
    with live.client() as client:
        response = client.post("/todos", data={"title": "learn python"})
        assert response.status_code == 303
        assert response.headers["Location"] == "/"

        body = client.get("/").text
        assert "learn python" in body


def test_invalid_title_keeps_draft(live: LiveServer) -> None:
    with live.client() as client:
        long = "x" * 201
        response = client.post("/todos", data={"title": long})

    assert response.status_code == 422
    assert "Task is too long" in response.text
    assert long in response.text


def test_escaping_over_a_socket(live: LiveServer) -> None:
    payload = "<script>alert(1)</script>"
    with live.client() as client:
        client.post("/todos", data={"title": payload})
        body = client.get("/").text

    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in body
    assert payload not in body


def test_filters_and_edit_over_a_socket(live: LiveServer) -> None:
    with live.client() as client:
        client.post("/todos", data={"title": "alpha"})
        client.post("/todos", data={"title": "beta"})
        client.post("/todos/1/toggle")

        assert "beta" in client.get("/?filter=active").text
        assert "alpha" not in client.get("/?filter=active").text
        assert "alpha" in client.get("/?filter=done").text

        page = client.get("/todos/2/edit").text
        assert ">beta</textarea>" in page

        response = client.post("/todos/2", data={"title": "beta edited"})
        assert response.status_code == 303
        assert "beta edited" in client.get("/").text


def test_wrong_methods_and_missing_rows(live: LiveServer) -> None:
    with live.client() as client:
        assert client.get("/todos").status_code == 405
        assert client.post("/todos/999/toggle").status_code == 404
        assert client.get("/does-not-exist").status_code == 404


def test_data_survives_a_restart(live: LiveServer, app) -> None:
    settings: Settings = app.extensions["settings"]

    with live.client() as client:
        client.post("/todos", data={"title": "persisted task"})

    live.stop()

    second_app = create_app(settings)
    second_server = LiveServer(second_app)
    try:
        with second_server.client() as client:
            assert "persisted task" in client.get("/").text
    finally:
        second_server.stop()
        database: Database = second_app.extensions["db"]
        database.close()


def test_concurrent_creates_lose_no_writes(live: LiveServer) -> None:
    def create(index: int) -> int:
        response = httpx.post(
            f"{live.url}/todos",
            data={"title": f"concurrent-{index}"},
            follow_redirects=False,
            timeout=10,
        )
        return response.status_code

    with ThreadPoolExecutor(max_workers=20) as pool:
        statuses = list(pool.map(create, range(20)))

    assert statuses == [303] * 20

    with live.client() as client:
        body = client.get("/").text

    for index in range(20):
        assert f"concurrent-{index}" in body
