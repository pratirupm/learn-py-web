from checkpoint import new_token, token_hash

def test_tokens() -> None:
    token = new_token()
    assert token_hash(token) != token
    assert len(token_hash(token)) == 64
