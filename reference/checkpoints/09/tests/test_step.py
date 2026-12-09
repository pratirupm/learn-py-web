from checkpoint import filter_todos

def test_filter() -> None:
    todos = [{"done": False}, {"done": True}]
    assert filter_todos(todos, "active") == [{"done": False}]
    assert filter_todos(todos, "done") == [{"done": True}]
