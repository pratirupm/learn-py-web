from checkpoint import Task


def test_row_is_coerced_into_a_task() -> None:
    task = Task.model_validate(
        {"id": 1, "user_id": 1, "title": "milk", "done": 0, "created_at": 1}
    )
    assert task.done is False
    assert task.title == "milk"
