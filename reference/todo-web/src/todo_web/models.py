"""Pydantic models shared by the database and the web layers."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class Todo(BaseModel):
    """A task as it exists in the database.

    Rows come back from PugSQL as dictionaries. Pydantic converts SQLite's
    ``0``/``1`` into ``False``/``True`` and makes the value immutable.
    """

    model_config = ConfigDict(frozen=True, extra="ignore")

    id: int
    title: str
    category: str = ""
    done: bool
    created_at: int
