from checkpoint import harness_ready

def test_harness() -> None:
    assert harness_ready() is True
