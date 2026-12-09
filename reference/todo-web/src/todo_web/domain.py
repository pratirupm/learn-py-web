"""The rules about a task title."""

from __future__ import annotations

from enum import StrEnum

MAX_TITLE_LEN = 200


class TodoFilter(StrEnum):
    """The supported views of the todo list."""

    all = "all"
    active = "active"
    done = "done"


def clean_title(raw: str) -> str:
    """Trim a title and reject empty or over-long values."""

    title = raw.strip()

    if not title:
        raise ValueError("Task cannot be empty.")

    if len(title) > MAX_TITLE_LEN:
        raise ValueError(f"Task is too long (max {MAX_TITLE_LEN} characters).")

    return title
