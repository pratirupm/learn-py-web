from __future__ import annotations


def test_health_returns_ok(client) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.text == "ok"
    assert response.headers["X-Request-ID"]


def test_index_shows_empty_state_and_form(client) -> None:
    response = client.get("/")

    assert response.status_code == 200
    body = response.text
    assert "Nothing here yet." in body
    assert 'action="/todos"' in body
    assert "/static/bootstrap.min.css" in body
    assert "<!doctype html>" in body


def test_create_redirects_then_lists_task(client) -> None:
    response = client.post("/todos", data={"title": "learn python"})

    assert response.status_code == 303
    assert response.headers["Location"] == "/"

    body = client.get("/").text
    assert "learn python" in body
    assert "1 active" in body


def test_invalid_titles_are_rejected_with_422(client) -> None:
    response = client.post("/todos", data={"title": "   "})
    assert response.status_code == 422
    assert "Task cannot be empty." in response.text

    long = "x" * 201
    response = client.post("/todos", data={"title": long})
    assert response.status_code == 422
    assert "Task is too long" in response.text
    assert long in response.text
    assert long not in client.get("/").text


def test_toggle_flips_done_state(client) -> None:
    client.post("/todos", data={"title": "toggle me"})

    response = client.post("/todos/1/toggle")
    assert response.status_code == 303
    assert "<del>toggle me</del>" in client.get("/").text

    response = client.post("/todos/1/toggle")
    assert response.status_code == 303
    assert "<del>toggle me</del>" not in client.get("/").text


def test_category_round_trip(client) -> None:
    response = client.post(
        "/todos",
        data={"title": "categorized", "category": "work"},
    )
    assert response.status_code == 303
    assert "Work" in client.get("/").text

    page = client.get("/todos/1/edit").text
    assert 'value="work" selected' in page

    response = client.post(
        "/todos/1",
        data={"title": "reclassified", "category": "learn"},
    )
    assert response.status_code == 303
    assert "Learn" in client.get("/").text
    page = client.get("/todos/1/edit").text
    assert 'value="learn" selected' in page
    assert 'value="work" selected' not in page


def test_unknown_category_is_rejected(client) -> None:
    response = client.post(
        "/todos",
        data={"title": "bad category", "category": "everything"},
    )

    assert response.status_code == 422
    assert "bad category" not in client.get("/").text


def test_delete_confirmation_does_not_delete(client) -> None:
    client.post("/todos", data={"title": "delete me"})

    page = client.get("/todos/1/delete")
    assert page.status_code == 200
    assert "delete me" in page.text
    assert 'action="/todos/1/delete"' in page.text
    assert "delete me" in client.get("/").text

    response = client.post("/todos/1/delete")
    assert response.status_code == 303
    assert "delete me" not in client.get("/").text

    assert client.get("/todos/999/delete").status_code == 404
    assert client.post("/todos/999/delete").status_code == 404
    assert client.post("/todos/999/toggle").status_code == 404


def test_filters_return_matching_subsets(client) -> None:
    client.post("/todos", data={"title": "alpha-task"})
    client.post("/todos", data={"title": "beta-task"})
    client.post("/todos/1/toggle")

    active = client.get("/?filter=active").text
    assert "beta-task" in active
    assert "alpha-task" not in active

    done = client.get("/?filter=done").text
    assert "alpha-task" in done
    assert "beta-task" not in done

    all_tasks = client.get("/?filter=all").text
    assert "alpha-task" in all_tasks
    assert "beta-task" in all_tasks

    assert client.get("/?filter=lol").status_code == 400


def test_edit_form_prefills_and_update_persists(client) -> None:
    client.post("/todos", data={"title": "old title"})

    page = client.get("/todos/1/edit").text
    assert ">old title</textarea>" in page
    assert 'action="/todos/1"' in page

    response = client.post("/todos/1", data={"title": "new title"})
    assert response.status_code == 303
    body = client.get("/").text
    assert "new title" in body
    assert "old title" not in body

    assert client.get("/todos/999/edit").status_code == 404
    assert client.post("/todos/999", data={"title": "nope"}).status_code == 404


def test_update_validation_keeps_the_draft(client) -> None:
    client.post("/todos", data={"title": "keep me"})

    response = client.post("/todos/1", data={"title": "  "})
    assert response.status_code == 422
    assert "Task cannot be empty." in response.text
    assert ">  </textarea>" in response.text
    assert "keep me" in client.get("/").text


def test_unknown_routes_and_wrong_methods(client) -> None:
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert "not found" in response.text

    assert client.get("/todos").status_code == 405
    assert client.post("/").status_code == 405


def test_oversized_request_is_413(client) -> None:
    response = client.post("/todos", data={"title": "x" * 20_000})

    assert response.status_code == 413
    assert "Request is too large." in response.text


def test_titles_are_html_escaped(client) -> None:
    payload = "<script>alert(1)</script>"
    client.post("/todos", data={"title": payload})

    body = client.get("/").text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in body
    assert payload not in body
