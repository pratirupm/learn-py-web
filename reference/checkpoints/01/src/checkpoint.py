def clean_title(raw: str) -> str:
    title = raw.strip()
    if not title:
        raise ValueError("Task cannot be empty.")
    if len(title) > 200:
        raise ValueError("Task is too long (max 200 characters).")
    return title
