from checkpoint import owns


def test_ownership_is_the_owner_id() -> None:
    assert owns(1, 1)
    assert not owns(1, 2)
