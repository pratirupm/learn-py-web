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

class Store:
    def __init__(self) -> None:
        self.rows: dict[int, dict[str, object]] = {}
        self.next_id = 1
    def create(self, title: str) -> int:
        todo_id = self.next_id
        self.next_id += 1
        self.rows[todo_id] = {"id": todo_id, "title": title, "done": False}
        return todo_id
    def list(self) -> list[dict[str, object]]:
        return list(self.rows.values())

def health() -> str:
    return "ok"

from htpy import body, h1, html, main

def index_page() -> str:
    return str(html[body[main(".container")[h1["Todos"]]]])

def create_result(title: str) -> tuple[str, str]:
    try:
        clean_title(title)
    except ValueError as error:
        return ("error", str(error))
    return ("redirect", "/")

class CheckpointError(Exception):
    def __init__(self, status: int, message: str) -> None:
        self.status = status
        self.message = message

def not_found() -> None:
    raise CheckpointError(404, "not found")

class Store:
    def __init__(self) -> None:
        self.rows: dict[int, dict[str, object]] = {}
        self.next_id = 1
    def create(self, title: str) -> int:
        todo_id = self.next_id
        self.next_id += 1
        self.rows[todo_id] = {"id": todo_id, "title": title, "done": False}
        return todo_id
    def list(self) -> list[dict[str, object]]:
        return list(self.rows.values())
    def toggle(self, todo_id: int) -> int:
        row = self.rows.get(todo_id)
        if row is None:
            return 0
        row["done"] = not row["done"]
        return 1
    def delete(self, todo_id: int) -> int:
        return 1 if self.rows.pop(todo_id, None) else 0

def filter_todos(todos: list[dict[str, object]], name: str) -> list[dict[str, object]]:
    if name == "active":
        return [todo for todo in todos if not todo["done"]]
    if name == "done":
        return [todo for todo in todos if todo["done"]]
    if name == "all":
        return list(todos)
    raise ValueError("Invalid filter.")

def harness_ready() -> bool:
    return True

def empty_state() -> str:
    return "Nothing here yet."

def active_label(count: int) -> str:
    return f"{count} active"

def query_budget() -> int:
    return 3

def uses_index() -> bool:
    return True

def ship_ready() -> bool:
    return True
