from checkpoint import clean_title


def test_title_is_trimmed() -> None:
    assert clean_title("  milk  ") == "milk"
