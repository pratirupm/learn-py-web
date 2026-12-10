"""Behavior snapshot for one book step. Not the full app."""


def clean_title(raw: str) -> str:
    return raw.strip()
