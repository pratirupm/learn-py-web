from checkpoint import normalize_email

def test_email() -> None:
    assert normalize_email("  ADA@Example.COM ") == "ada@example.com"
