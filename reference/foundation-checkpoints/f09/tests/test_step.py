from checkpoint import new_token, sha256_hex

def test_toolkit() -> None:
    assert new_token() != new_token()
    assert len(sha256_hex("x")) == 64
