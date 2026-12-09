from __future__ import annotations

import pytest

from todo_web.domain import MAX_TITLE_LEN, clean_title


def test_title_is_trimmed() -> None:
    assert clean_title("  buy milk  ") == "buy milk"


def test_empty_title_is_rejected() -> None:
    with pytest.raises(ValueError, match="Task cannot be empty."):
        clean_title("   ")


def test_too_long_title_is_rejected() -> None:
    long_title = "x" * (MAX_TITLE_LEN + 1)
    with pytest.raises(ValueError, match="too long"):
        clean_title(long_title)


def test_unicode_title_counts_characters() -> None:
    title = "café ☕"
    assert clean_title(f"  {title}  ") == title
