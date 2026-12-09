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

import time
from collections.abc import Callable
from functools import wraps
from typing import ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")

def timed(function: Callable[P, R]) -> Callable[P, R]:
    @wraps(function)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = time.perf_counter()
        result = function(*args, **kwargs)
        print(f"{function.__name__}: {time.perf_counter() - start:.4f}s")
        return result
    return wrapper

class Connection:
    def __init__(self) -> None:
        self.open = False
    def __enter__(self) -> "Connection":
        self.open = True
        return self
    def __exit__(self, exc_type, exc, tb) -> None:
        self.open = False

import hashlib
import secrets

def new_token() -> str:
    return secrets.token_urlsafe(32)

def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()

import threading
from queue import Queue

class Counter:
    def __init__(self) -> None:
        self.value = 0
        self._lock = threading.Lock()
    def add_many(self, count: int) -> None:
        for _ in range(count):
            with self._lock:
                self.value += 1

def double_all(numbers: list[int]) -> list[int]:
    jobs: Queue[int | None] = Queue()
    results: list[int] = []
    for number in numbers:
        jobs.put(number)
    jobs.put(None)
    def worker() -> None:
        while True:
            item = jobs.get()
            try:
                if item is None:
                    return
                results.append(item * 2)
            finally:
                jobs.task_done()
    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()
    jobs.join()
    return results
