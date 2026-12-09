import pytest
from checkpoint import CheckpointError, not_found

def test_error() -> None:
    with pytest.raises(CheckpointError) as exc:
        not_found()
    assert exc.value.status == 404
