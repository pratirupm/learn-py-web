from __future__ import annotations

from conftest import csrf_from


async def test_web_creation_is_visible_to_api(auth_client, api_client, db_session) -> None:
    page = await auth_client.get("/tasks")
    token = csrf_from(page.text)
    response = await auth_client.post("/tasks", data={"title": "from the web", "csrf_token": token})
    assert response.status_code == 303
    response = await api_client.get("/api/v1/tasks")
    assert response.status_code == 200
    assert [task["title"] for task in response.json()] == ["from the web"]


async def test_api_creation_is_visible_to_web(auth_client, api_client, db_session) -> None:
    response = await api_client.post("/api/v1/tasks", json={"title": "from the api"})
    assert response.status_code == 201
    page = await auth_client.get("/tasks")
    assert "from the api" in page.text
