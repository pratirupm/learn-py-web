from checkpoint import format_price

def test_price() -> None:
    assert format_price(1234) == "$12.34"
