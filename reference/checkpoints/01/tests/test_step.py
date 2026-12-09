import pytest
from checkpoint import clean_title

def test_title() -> None:
    assert clean_title("  milk  ") == "milk"
    with pytest.raises(ValueError):
        clean_title("   ")
