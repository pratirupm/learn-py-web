from __future__ import annotations

from todo_web.services import tasks as service


async def test_api_lists_tasks(api_client, db_session, user) -> None:
    task = await service.create_task(db_session, user_id=user.id, title="Buy milk")
    response = await api_client.get("/api/v1/tasks")
    assert response.status_code == 200
    assert response.json() == [
        {
            "id": task.id,
            "title": "Buy milk",
            "category": "",
            "done": False,
            "created_at": task.created_at,
        }
    ]


async def test_api_create_update_delete(api_client, db_session, user) -> None:
    response = await api_client.post(
        "/api/v1/tasks", json={"title": "  Buy milk  ", "category": "errand"}
    )
    assert response.status_code == 201
    task = response.json()
    assert task["title"] == "Buy milk"

    response = await api_client.patch(f"/api/v1/tasks/{task['id']}", json={"title": "Buy oat milk"})
    assert response.status_code == 200
    assert response.json()["title"] == "Buy oat milk"

    response = await api_client.delete(f"/api/v1/tasks/{task['id']}")
    assert response.status_code == 204
    assert (await api_client.get(f"/api/v1/tasks/{task['id']}")).status_code == 404


async def test_api_requires_token(client) -> None:
    response = await client.get("/api/v1/tasks")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


async def test_api_rejects_missing_scope(app, client, db_session, user) -> None:
    token = await app.state.tokens.create(
        db_session, user_id=user.id, name="read", scopes=("todos:read",)
    )
    client.headers["Authorization"] = f"Bearer {token}"
    response = await client.post("/api/v1/tasks", json={"title": "nope"})
    assert response.status_code == 403
    assert "todos:write" in response.json()["error"]["message"]


async def test_openapi_is_available(client) -> None:
    response = await client.get("/api/openapi.json")
    assert response.status_code == 200
    assert "/api/v1/tasks" in response.json()["paths"]


async def test_api_get_one_and_404(api_client, db_session, user) -> None:
    task = await service.create_task(db_session, user_id=user.id, title="one")
    response = await api_client.get(f"/api/v1/tasks/{task.id}")
    assert response.status_code == 200
    assert response.json()["title"] == "one"
    response = await api_client.get("/api/v1/tasks/9999")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


async def test_api_validation_error(api_client) -> None:
    response = await api_client.post("/api/v1/tasks", json={"title": "   "})
    assert response.status_code == 422
    assert response.json()["error"]["fields"]["title"] == "Task cannot be empty."


async def test_expired_and_revoked_tokens(app, client, db_session, user) -> None:
    token = await app.state.tokens.create(db_session, user_id=user.id, name="short", ttl_days=-1)
    client.headers["Authorization"] = f"Bearer {token}"
    assert (await client.get("/api/v1/tasks")).status_code == 401

    token = await app.state.tokens.create(
        db_session, user_id=user.id, name="revoke", scopes=("todos:read",)
    )
    principal = await app.state.tokens.verify(db_session, token)
    assert principal is not None
    assert await app.state.tokens.list_for_user(db_session, user_id=user.id)
    await app.state.tokens.revoke(db_session, user_id=user.id, token_id=principal.token_id)
    assert await app.state.tokens.verify(db_session, token) is None
