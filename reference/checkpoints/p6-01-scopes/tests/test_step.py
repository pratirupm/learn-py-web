from checkpoint import has_scope


def test_scope_must_be_present() -> None:
    assert has_scope(frozenset({"todos:read"}), "todos:read")
    assert not has_scope(frozenset({"todos:read"}), "todos:write")
