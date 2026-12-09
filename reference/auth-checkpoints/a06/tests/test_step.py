from checkpoint import csrf_ok

def test_csrf() -> None:
    assert csrf_ok("token", "token", "anon")
    assert not csrf_ok("token", "other", "anon")
    assert not csrf_ok(None, "token", "anon")
