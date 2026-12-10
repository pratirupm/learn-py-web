"""Behavior snapshot for one book step. Not the full app."""


import hmac
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

MAX_TITLE_LEN = 200
MIN_PASSWORD_LEN = 12


def clean_title(raw: str) -> str:
    title = raw.strip()
    if not title:
        raise ValueError("Task cannot be empty.")
    if len(title) > MAX_TITLE_LEN:
        raise ValueError("Task is too long.")
    return title


class Task(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    id: int
    user_id: int
    title: str
    category: str = ""
    done: bool
    created_at: int


class TaskFilter(StrEnum):
    all = "all"
    active = "active"
    done = "done"


def filter_tasks(tasks: list[Task], status: TaskFilter) -> list[Task]:
    if status is TaskFilter.active:
        return [task for task in tasks if not task.done]
    if status is TaskFilter.done:
        return [task for task in tasks if task.done]
    return list(tasks)


def task_counts(tasks: list[Task]) -> tuple[int, int, int]:
    active = sum(1 for task in tasks if not task.done)
    done = sum(1 for task in tasks if task.done)
    return len(tasks), active, done


def validate_password(password: str) -> None:
    if len(password) < MIN_PASSWORD_LEN:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LEN} characters.")


def normalize_email(email: str) -> str:
    return email.strip().lower()


def csrf_ok(cookie: str | None, form: str | None) -> bool:
    if not cookie or not form:
        return False
    return hmac.compare_digest(cookie, form)


def owns(task_user_id: int, user_id: int) -> bool:
    return task_user_id == user_id


def has_scope(scopes: frozenset[str], needed: str) -> bool:
    return needed in scopes


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    category: str
    done: bool
    created_at: int
