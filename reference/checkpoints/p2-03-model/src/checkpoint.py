"""Behavior snapshot for one book step. Not the full app."""


from pydantic import BaseModel, ConfigDict

MAX_TITLE_LEN = 200


def clean_title(raw: str) -> str:
    title = raw.strip()
    if not title:
        raise ValueError("Task cannot be empty.")
    if len(title) > MAX_TITLE_LEN:
        raise ValueError("Task is too long.")
    return title


class Task(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    id: int
    user_id: int
    title: str
    category: str = ""
    done: bool
    created_at: int
