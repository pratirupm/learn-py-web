from checkpoint import rate_limiter_ready

def test_rate_limit() -> None:
    assert rate_limiter_ready() is True
