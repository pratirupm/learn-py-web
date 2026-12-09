from checkpoint import active_label, empty_state

def test_usable() -> None:
    assert empty_state() == "Nothing here yet."
    assert active_label(2) == "2 active"
