def greet(name: str) -> str:
    if not name:
        return "Hello, stranger!"
    return f"Hello, {name}!"

def format_price(cents: int, symbol: str = "$") -> str:
    return f"{symbol}{cents / 100:.2f}"

def summarize(todos: list[dict[str, object]]) -> dict[str, int]:
    counts = {"active": 0, "done": 0}
    for todo in todos:
        counts["done" if todo["done"] else "active"] += 1
    return counts

from dataclasses import dataclass

@dataclass(frozen=True)
class Todo:
    title: str
    done: bool = False

class InvalidId(ValueError):
    pass

def parse_id(raw: str) -> int:
    try:
        value = int(raw)
    except ValueError as error:
        raise InvalidId("The id must be a number.") from error
    if value <= 0:
        raise InvalidId("The id must be positive.")
    return value

from collections.abc import Iterable

def active_titles(todos: Iterable[dict[str, object]]) -> Iterable[str]:
    for todo in todos:
        if not todo["done"]:
            yield str(todo["title"])

def module_name() -> str:
    return "first_python"
