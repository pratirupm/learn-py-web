from __future__ import annotations

from conftest import csrf_from

from todo_web.services import tasks as service


async def test_tasks_page_lists_tasks(auth_client, db_session, user) -> None:
    await service.create_task(db_session, user_id=user.id, title="Buy milk")
    response = await auth_client.get("/tasks")
    assert response.status_code == 200
    assert "Buy milk" in response.text
    assert "1 active" in response.text


async def test_create_task_requires_csrf(auth_client, db_session, user) -> None:
    response = await auth_client.post("/tasks", data={"title": "No token"})
    assert response.status_code == 403
    tasks = await service.list_tasks(db_session, user_id=user.id)
    assert tasks == []


async def test_create_task(auth_client, db_session, user) -> None:
    page = await auth_client.get("/tasks")
    token = csrf_from(page.text)
    response = await auth_client.post(
        "/tasks",
        data={"title": "  Buy milk  ", "category": "errand", "csrf_token": token},
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/tasks"
    tasks = await service.list_tasks(db_session, user_id=user.id)
    assert [task.title for task in tasks] == ["Buy milk"]


async def test_create_task_shows_validation_error(auth_client, db_session, user) -> None:
    page = await auth_client.get("/tasks")
    token = csrf_from(page.text)
    response = await auth_client.post("/tasks", data={"title": "   ", "csrf_token": token})
    assert response.status_code == 422
    assert "Task cannot be empty." in response.text


async def test_toggle_edit_delete(auth_client, db_session, user) -> None:
    task = await service.create_task(db_session, user_id=user.id, title="old")
    page = await auth_client.get("/tasks")
    token = csrf_from(page.text)
    response = await auth_client.post(f"/tasks/{task.id}/toggle", data={"csrf_token": token})
    assert response.status_code == 303
    updated = await service.get_task(db_session, user_id=user.id, task_id=task.id)
    assert updated.done is True

    edit = await auth_client.get(f"/tasks/{task.id}/edit")
    assert edit.status_code == 200
    token = csrf_from(edit.text)
    response = await auth_client.post(
        f"/tasks/{task.id}",
        data={"title": "new", "category": "work", "csrf_token": token},
    )
    assert response.status_code == 303
    updated = await service.get_task(db_session, user_id=user.id, task_id=task.id)
    assert updated.title == "new"

    delete = await auth_client.get(f"/tasks/{task.id}/delete")
    token = csrf_from(delete.text)
    response = await auth_client.post(f"/tasks/{task.id}/delete", data={"csrf_token": token})
    assert response.status_code == 303


async def test_anonymous_user_is_redirected(client) -> None:
    response = await client.get("/tasks")
    assert response.status_code == 303
    assert response.headers["location"].startswith("/login?next=")


async def test_invalid_csrf_on_toggle_and_delete(auth_client, db_session, user) -> None:
    task = await service.create_task(db_session, user_id=user.id, title="one")
    response = await auth_client.post(f"/tasks/{task.id}/toggle", data={"csrf_token": "forged"})
    assert response.status_code == 403
    response = await auth_client.post(f"/tasks/{task.id}/delete", data={"csrf_token": "forged"})
    assert response.status_code == 403


async def test_missing_task_pages(auth_client, user) -> None:
    for path in ["/tasks/9999/edit", "/tasks/9999/delete"]:
        response = await auth_client.get(path)
        assert response.status_code == 404
        assert "does not exist" in response.text


async def test_invalid_filter_falls_back_to_all(auth_client) -> None:
    response = await auth_client.get("/tasks?filter=nope")
    assert response.status_code == 200


async def test_edit_validation_error(auth_client, db_session, user) -> None:
    task = await service.create_task(db_session, user_id=user.id, title="old")
    page = await auth_client.get(f"/tasks/{task.id}/edit")
    token = csrf_from(page.text)
    response = await auth_client.post(
        f"/tasks/{task.id}", data={"title": "   ", "csrf_token": token}
    )
    assert response.status_code == 422
    assert "Task cannot be empty." in response.text
