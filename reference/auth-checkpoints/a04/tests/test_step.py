from checkpoint import reset_expired

def test_expiry() -> None:
    assert reset_expired(100, 101)
    assert not reset_expired(101, 100)
