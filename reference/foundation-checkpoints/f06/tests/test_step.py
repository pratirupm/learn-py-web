from checkpoint import active_titles

def test_generator() -> None:
    result = active_titles([{"title": "a", "done": False}, {"title": "b", "done": True}])
    assert next(result) == "a"
