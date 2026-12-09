from __future__ import annotations

import pytest
from pydantic import ValidationError

from todo_web.models import Todo


def test_row_is_coerced_into_a_todo() -> None:
    todo = Todo.model_validate(
        {"id": 1, "title": "buy milk", "done": 0, "created_at": 1}
    )

    assert todo.done is False
    assert todo.title == "buy milk"


def test_todo_is_frozen() -> None:
    todo = Todo.model_validate(
        {"id": 1, "title": "buy milk", "done": 1, "created_at": 1}
    )

    with pytest.raises(ValidationError):
        todo.__setattr__("title", "changed")
