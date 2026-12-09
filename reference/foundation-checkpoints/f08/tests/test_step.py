from checkpoint import Connection, timed

@timed
def add(a: int, b: int) -> int:
    return a + b

def test_decorator_and_context() -> None:
    assert add(2, 3) == 5
    with Connection() as connection:
        assert connection.open
    assert not connection.open
