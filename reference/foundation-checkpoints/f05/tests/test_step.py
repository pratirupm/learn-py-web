import pytest
from checkpoint import InvalidId, parse_id

def test_parse() -> None:
    assert parse_id("4") == 4
    with pytest.raises(InvalidId):
        parse_id("x")
