"""Behavior snapshot for one book step. Not the full app."""


MAX_TITLE_LEN = 200


def clean_title(raw: str) -> str:
    title = raw.strip()
    if not title:
        raise ValueError("Task cannot be empty.")
    if len(title) > MAX_TITLE_LEN:
        raise ValueError("Task is too long.")
    return title
