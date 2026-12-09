from __future__ import annotations

from pathlib import Path

import pytest

from todo_web.db import Database
from todo_web.models import Todo


@pytest.fixture
def database(tmp_path: Path):
    instance = Database(tmp_path / "todos.db")
    yield instance
    instance.close()


def test_create_and_list(database: Database) -> None:
    todo_id = database.queries.create_todo(title="buy milk", category="", created_at=1)

    rows = list(database.queries.list_todos(done=None))
    assert todo_id == 1
    assert [row["title"] for row in rows] == ["buy milk"]
    assert database.queries.count_todos(done=None) == 1


def test_toggle_and_filter(database: Database) -> None:
    todo_id = database.queries.create_todo(title="buy milk", category="", created_at=1)

    assert database.queries.toggle_todo(todo_id=todo_id) == 1
    assert database.queries.count_todos(done=1) == 1
    assert database.queries.count_todos(done=0) == 0

    assert database.queries.toggle_todo(todo_id=todo_id) == 1
    assert database.queries.count_todos(done=0) == 1


def test_update_and_delete(database: Database) -> None:
    todo_id = database.queries.create_todo(title="old", category="", created_at=1)

    assert database.queries.update_todo(todo_id=todo_id, title="new", category="") == 1
    row = database.queries.get_todo(todo_id=todo_id)
    assert row is not None
    assert Todo.model_validate(row).title == "new"

    assert database.queries.delete_todo(todo_id=todo_id) == 1
    assert database.queries.get_todo(todo_id=todo_id) is None


def test_missing_rows_are_none_or_zero(database: Database) -> None:
    assert database.queries.get_todo(todo_id=99) is None
    assert database.queries.toggle_todo(todo_id=99) == 0
    assert database.queries.delete_todo(todo_id=99) == 0
    assert database.queries.update_todo(todo_id=99, title="x", category="") == 0


def test_titles_are_bound_not_formatted(database: Database) -> None:
    payload = "'; DROP TABLE todos; --"
    todo_id = database.queries.create_todo(title=payload, category="", created_at=1)

    row = database.queries.get_todo(todo_id=todo_id)
    assert row is not None
    assert Todo.model_validate(row).title == payload
    assert database.queries.count_todos(done=None) == 1
