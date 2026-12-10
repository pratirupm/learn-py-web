import pytest

from checkpoint import validate_password


def test_weak_password_is_rejected() -> None:
    with pytest.raises(ValueError):
        validate_password("short")
    validate_password("a long enough password")
