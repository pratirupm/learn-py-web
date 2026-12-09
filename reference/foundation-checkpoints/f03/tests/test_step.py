from checkpoint import summarize

def test_summary() -> None:
    assert summarize([{"done": False}, {"done": True}]) == {"active": 1, "done": 1}
