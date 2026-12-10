from checkpoint import Task, TaskOut


def test_api_shape_excludes_the_owner() -> None:
    task = Task(id=1, user_id=7, title="milk", done=False, created_at=1)
    out = TaskOut.model_validate(task)
    assert out.model_dump() == {
        "id": 1,
        "title": "milk",
        "category": "",
        "done": False,
        "created_at": 1,
    }
