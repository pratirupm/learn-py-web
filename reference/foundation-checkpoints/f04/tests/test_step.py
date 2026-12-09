from checkpoint import Todo

def test_todo() -> None:
    assert Todo("milk") == Todo("milk")
    assert Todo("milk").done is False
