from checkpoint import Todo

def test_model() -> None:
    todo = Todo.model_validate({"id": 1, "title": "milk", "done": 0, "created_at": 1})
    assert todo.done is False
