from checkpoint import csrf_ok


def test_csrf_requires_matching_values() -> None:
    assert csrf_ok("abc", "abc")
    assert not csrf_ok("abc", "def")
    assert not csrf_ok(None, "abc")
