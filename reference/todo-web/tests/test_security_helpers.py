from todo_web.security import CSRF, RateLimiter, hash_token, new_token


def test_csrf_round_trip() -> None:
    csrf = CSRF("a" * 32)
    token = csrf.new()
    assert csrf.valid_signature(token)
    assert csrf.validate(token, token)
    assert not csrf.validate(token, csrf.new())
    assert not csrf.validate(None, token)


def test_rate_limiter() -> None:
    limiter = RateLimiter()
    assert limiter.allow("k", 2, 60)
    assert limiter.allow("k", 2, 60)
    assert not limiter.allow("k", 2, 60)
    limiter.reset()
    assert limiter.allow("k", 2, 60)


def test_tokens_are_random_and_hashed() -> None:
    first, second = new_token(), new_token()
    assert first != second
    assert hash_token(first) != first
    assert len(hash_token(first)) == 64
