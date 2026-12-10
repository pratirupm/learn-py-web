from checkpoint import normalize_email


def test_email_is_trimmed_and_lowercased() -> None:
    assert normalize_email("  Ada@Example.COM ") == "ada@example.com"
