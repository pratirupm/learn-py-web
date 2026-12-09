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
