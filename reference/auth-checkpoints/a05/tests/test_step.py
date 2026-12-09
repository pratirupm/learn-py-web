from checkpoint import owns

def test_ownership() -> None:
    assert owns(1, 1)
    assert not owns(1, 2)
