from checkpoint import query_budget, uses_index

def test_performance() -> None:
    assert query_budget() <= 3
    assert uses_index() is True
