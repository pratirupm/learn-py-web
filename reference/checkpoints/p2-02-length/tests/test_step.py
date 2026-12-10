import pytest

from checkpoint import clean_title


def test_empty_and_long_titles_are_rejected() -> None:
    with pytest.raises(ValueError):
        clean_title("   ")
    with pytest.raises(ValueError):
        clean_title("x" * 201)
