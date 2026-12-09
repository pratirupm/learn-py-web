def clean_title(raw: str) -> str:
    title = raw.strip()
    if not title:
        raise ValueError("Task cannot be empty.")
    if len(title) > 200:
        raise ValueError("Task is too long (max 200 characters).")
    return title

from pydantic import BaseModel, ConfigDict

class Todo(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")
    id: int
    title: str
    done: bool
    created_at: int
