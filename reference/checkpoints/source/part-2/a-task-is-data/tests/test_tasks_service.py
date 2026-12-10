from __future__ import annotations

import pytest

from todo_web.errors import InvalidInput, NotFound
from todo_web.models import TaskFilter
from todo_web.services import tasks as service


async def test_create_and_list_tasks(db_session, user) -> None:
    task = await service.create_task(
        db_session, user_id=user.id, title="  Buy milk  ", category="errand"
    )
    assert task.title == "Buy milk"
    assert task.category == "errand"
    assert task.done is False

    tasks = await service.list_tasks(db_session, user_id=user.id)
    assert [item.id for item in tasks] == [task.id]


async def test_empty_title_is_rejected(db_session, user) -> None:
    with pytest.raises(InvalidInput, match="empty"):
        await service.create_task(db_session, user_id=user.id, title="   ")


async def test_long_title_is_rejected(db_session, user) -> None:
    with pytest.raises(InvalidInput, match="too long"):
        await service.create_task(db_session, user_id=user.id, title="x" * 201)


async def test_filters_and_counts(db_session, user) -> None:
    first = await service.create_task(db_session, user_id=user.id, title="one")
    await service.create_task(db_session, user_id=user.id, title="two")
    await service.toggle_task(db_session, user_id=user.id, task_id=first.id)

    active = await service.list_tasks(db_session, user_id=user.id, status=TaskFilter.active)
    done = await service.list_tasks(db_session, user_id=user.id, status=TaskFilter.done)
    assert [task.title for task in active] == ["two"]
    assert [task.title for task in done] == ["one"]
    assert await service.task_counts(db_session, user_id=user.id) == (2, 1, 1)


async def test_ownership_is_enforced(db_session, user, app) -> None:
    other = await app.state.auth.signup(
        db_session, email="grace@example.com", password="correct horse battery staple"
    )
    task = await service.create_task(db_session, user_id=user.id, title="private")
    with pytest.raises(NotFound):
        await service.get_task(db_session, user_id=other.id, task_id=task.id)
    with pytest.raises(NotFound):
        await service.toggle_task(db_session, user_id=other.id, task_id=task.id)


async def test_update_and_delete(db_session, user) -> None:
    task = await service.create_task(db_session, user_id=user.id, title="old")
    updated = await service.update_task(
        db_session,
        user_id=user.id,
        task_id=task.id,
        title="new",
        category="work",
    )
    assert updated.title == "new"
    assert updated.category == "work"
    await service.delete_task(db_session, user_id=user.id, task_id=task.id)
    with pytest.raises(NotFound):
        await service.get_task(db_session, user_id=user.id, task_id=task.id)
