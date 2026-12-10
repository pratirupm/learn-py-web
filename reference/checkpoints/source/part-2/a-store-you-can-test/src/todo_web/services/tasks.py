"""Task business rules shared by the web and API adapters."""

from __future__ import annotations

import time

from sqlalchemy.ext.asyncio import AsyncSession

from ..errors import InvalidInput, NotFound
from ..models import Task, TaskFilter
from ..queries import QUERIES

MAX_TITLE_LEN = 200
CATEGORIES = ("", "work", "personal", "errand", "learn")


def clean_title(raw: str) -> str:
    title = raw.strip()
    if not title:
        raise InvalidInput({"title": "Task cannot be empty."})
    if len(title) > MAX_TITLE_LEN:
        raise InvalidInput({"title": f"Task is too long (max {MAX_TITLE_LEN} characters)."})
    return title


def clean_category(raw: str) -> str:
    category = raw.strip().lower()
    if category not in CATEGORIES:
        raise InvalidInput({"category": "Choose a valid category."})
    return category


def _task(row: object) -> Task:
    return Task.model_validate(row)


async def list_tasks(
    session: AsyncSession, *, user_id: int, status: TaskFilter = TaskFilter.all
) -> list[Task]:
    done = None if status is TaskFilter.all else status is TaskFilter.done
    rows = await QUERIES["list_tasks"].execute(
        session, user_id=user_id, done=int(done) if done is not None else None
    )
    return [_task(row) for row in rows]  # type: ignore[union-attr]


async def get_task(session: AsyncSession, *, user_id: int, task_id: int) -> Task:
    row = await QUERIES["get_task"].execute(session, task_id=task_id, user_id=user_id)
    if row is None:
        raise NotFound("Task not found.")
    return _task(row)


async def create_task(
    session: AsyncSession, *, user_id: int, title: str, category: str = ""
) -> Task:
    title = clean_title(title)
    category = clean_category(category)
    row = await QUERIES["create_task"].execute(
        session,
        user_id=user_id,
        title=title,
        category=category,
        created_at=int(time.time()),
    )
    await session.commit()
    return _task(row)


async def update_task(
    session: AsyncSession,
    *,
    user_id: int,
    task_id: int,
    title: str,
    category: str = "",
) -> Task:
    title = clean_title(title)
    category = clean_category(category)
    row = await QUERIES["update_task"].execute(
        session, task_id=task_id, user_id=user_id, title=title, category=category
    )
    if row is None:
        raise NotFound("Task not found.")
    await session.commit()
    return _task(row)


async def toggle_task(session: AsyncSession, *, user_id: int, task_id: int) -> Task:
    row = await QUERIES["toggle_task"].execute(session, task_id=task_id, user_id=user_id)
    if row is None:
        raise NotFound("Task not found.")
    await session.commit()
    return _task(row)


async def delete_task(session: AsyncSession, *, user_id: int, task_id: int) -> None:
    affected = await QUERIES["delete_task"].execute(session, task_id=task_id, user_id=user_id)
    if not affected:
        raise NotFound("Task not found.")
    await session.commit()


async def task_counts(session: AsyncSession, *, user_id: int) -> tuple[int, int, int]:
    row = await QUERIES["task_counts"].execute(session, user_id=user_id)
    assert row is not None
    return int(row["total"]), int(row["active"]), int(row["done"])
