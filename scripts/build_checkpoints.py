#!/usr/bin/env python3
"""Generate small behavior snapshots for the checkpoint runner.

Each snapshot contains the code for every step up to that point plus one
probe test for the newest behavior. The snapshots are teaching evidence, not
byte-for-byte copies of the reference apps.
"""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "reference"

FOUNDATION = [
    ("f00", "", ""),
    (
        "f01",
        '''
def greet(name: str) -> str:
    if not name:
        return "Hello, stranger!"
    return f"Hello, {name}!"
''',
        '''
from checkpoint import greet

def test_greet() -> None:
    assert greet("Ada") == "Hello, Ada!"
    assert greet("") == "Hello, stranger!"
''',
    ),
    (
        "f02",
        '''
def format_price(cents: int, symbol: str = "$") -> str:
    return f"{symbol}{cents / 100:.2f}"
''',
        '''
from checkpoint import format_price

def test_price() -> None:
    assert format_price(1234) == "$12.34"
''',
    ),
    (
        "f03",
        '''
def summarize(todos: list[dict[str, object]]) -> dict[str, int]:
    counts = {"active": 0, "done": 0}
    for todo in todos:
        counts["done" if todo["done"] else "active"] += 1
    return counts
''',
        '''
from checkpoint import summarize

def test_summary() -> None:
    assert summarize([{"done": False}, {"done": True}]) == {"active": 1, "done": 1}
''',
    ),
    (
        "f04",
        '''
from dataclasses import dataclass

@dataclass(frozen=True)
class Todo:
    title: str
    done: bool = False
''',
        '''
from checkpoint import Todo

def test_todo() -> None:
    assert Todo("milk") == Todo("milk")
    assert Todo("milk").done is False
''',
    ),
    (
        "f05",
        '''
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
''',
        '''
import pytest
from checkpoint import InvalidId, parse_id

def test_parse() -> None:
    assert parse_id("4") == 4
    with pytest.raises(InvalidId):
        parse_id("x")
''',
    ),
    (
        "f06",
        '''
from collections.abc import Iterable

def active_titles(todos: Iterable[dict[str, object]]) -> Iterable[str]:
    for todo in todos:
        if not todo["done"]:
            yield str(todo["title"])
''',
        '''
from checkpoint import active_titles

def test_generator() -> None:
    result = active_titles([{"title": "a", "done": False}, {"title": "b", "done": True}])
    assert next(result) == "a"
''',
    ),
    (
        "f07",
        '''
def module_name() -> str:
    return "first_python"
''',
        '''
from checkpoint import module_name

def test_module() -> None:
    assert module_name() == "first_python"
''',
    ),
    (
        "f08",
        '''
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
''',
        '''
from checkpoint import Connection, timed

@timed
def add(a: int, b: int) -> int:
    return a + b

def test_decorator_and_context() -> None:
    assert add(2, 3) == 5
    with Connection() as connection:
        assert connection.open
    assert not connection.open
''',
    ),
    (
        "f09",
        '''
import hashlib
import secrets

def new_token() -> str:
    return secrets.token_urlsafe(32)

def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()
''',
        '''
from checkpoint import new_token, sha256_hex

def test_toolkit() -> None:
    assert new_token() != new_token()
    assert len(sha256_hex("x")) == 64
''',
    ),
    (
        "f10",
        '''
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
''',
        '''
import threading
from checkpoint import Counter, double_all

def test_concurrency() -> None:
    counter = Counter()
    threads = [threading.Thread(target=counter.add_many, args=(1000,)) for _ in range(2)]
    for thread in threads: thread.start()
    for thread in threads: thread.join()
    assert counter.value == 2000
    assert sorted(double_all([1, 2, 3])) == [2, 4, 6]
''',
    ),
]

SINGLE = [
    ("00", "", ""),
    (
        "01",
        '''
def clean_title(raw: str) -> str:
    title = raw.strip()
    if not title:
        raise ValueError("Task cannot be empty.")
    if len(title) > 200:
        raise ValueError("Task is too long (max 200 characters).")
    return title
''',
        '''
import pytest
from checkpoint import clean_title

def test_title() -> None:
    assert clean_title("  milk  ") == "milk"
    with pytest.raises(ValueError):
        clean_title("   ")
''',
    ),
    (
        "02",
        '''
from pydantic import BaseModel, ConfigDict

class Todo(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")
    id: int
    title: str
    done: bool
    created_at: int
''',
        '''
from checkpoint import Todo

def test_model() -> None:
    todo = Todo.model_validate({"id": 1, "title": "milk", "done": 0, "created_at": 1})
    assert todo.done is False
''',
    ),
    (
        "03",
        '''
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
''',
        '''
from checkpoint import Store

def test_store() -> None:
    store = Store()
    todo_id = store.create("milk")
    assert store.list()[0]["title"] == "milk"
    assert todo_id == 1
''',
    ),
    (
        "04",
        '''
def health() -> str:
    return "ok"
''',
        '''
from checkpoint import health

def test_health() -> None:
    assert health() == "ok"
''',
    ),
    (
        "05",
        '''
from htpy import body, h1, html, main

def index_page() -> str:
    return str(html[body[main(".container")[h1["Todos"]]]])
''',
        '''
from checkpoint import index_page

def test_html() -> None:
    page = index_page()
    assert "<!doctype html>" in page
    assert "<h1>Todos</h1>" in page
''',
    ),
    (
        "06",
        '''
def create_result(title: str) -> tuple[str, str]:
    try:
        clean_title(title)
    except ValueError as error:
        return ("error", str(error))
    return ("redirect", "/")
''',
        '''
from checkpoint import create_result

def test_form() -> None:
    assert create_result("milk") == ("redirect", "/")
    assert create_result("   ")[0] == "error"
''',
    ),
    (
        "07",
        '''
class CheckpointError(Exception):
    def __init__(self, status: int, message: str) -> None:
        self.status = status
        self.message = message

def not_found() -> None:
    raise CheckpointError(404, "not found")
''',
        '''
import pytest
from checkpoint import CheckpointError, not_found

def test_error() -> None:
    with pytest.raises(CheckpointError) as exc:
        not_found()
    assert exc.value.status == 404
''',
    ),
    (
        "08",
        '''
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
''',
        '''
from checkpoint import Store

def test_toggle_delete() -> None:
    store = Store()
    todo_id = store.create("milk")
    assert store.toggle(todo_id) == 1
    assert store.delete(todo_id) == 1
''',
    ),
    (
        "09",
        '''
def filter_todos(todos: list[dict[str, object]], name: str) -> list[dict[str, object]]:
    if name == "active":
        return [todo for todo in todos if not todo["done"]]
    if name == "done":
        return [todo for todo in todos if todo["done"]]
    if name == "all":
        return list(todos)
    raise ValueError("Invalid filter.")
''',
        '''
from checkpoint import filter_todos

def test_filter() -> None:
    todos = [{"done": False}, {"done": True}]
    assert filter_todos(todos, "active") == [{"done": False}]
    assert filter_todos(todos, "done") == [{"done": True}]
''',
    ),
    (
        "10",
        '''
def harness_ready() -> bool:
    return True
''',
        '''
from checkpoint import harness_ready

def test_harness() -> None:
    assert harness_ready() is True
''',
    ),
    (
        "11",
        '''
def empty_state() -> str:
    return "Nothing here yet."

def active_label(count: int) -> str:
    return f"{count} active"
''',
        '''
from checkpoint import active_label, empty_state

def test_usable() -> None:
    assert empty_state() == "Nothing here yet."
    assert active_label(2) == "2 active"
''',
    ),
    (
        "12",
        '''
def query_budget() -> int:
    return 3

def uses_index() -> bool:
    return True
''',
        '''
from checkpoint import query_budget, uses_index

def test_performance() -> None:
    assert query_budget() <= 3
    assert uses_index() is True
''',
    ),
    (
        "13",
        '''
def ship_ready() -> bool:
    return True
''',
        '''
from checkpoint import ship_ready

def test_ship() -> None:
    assert ship_ready() is True
''',
    ),
]

AUTH = [
    ("a00", "", ""),
    (
        "a01",
        '''
def normalize_email(value: str) -> str:
    return value.strip().lower()
''',
        '''
from checkpoint import normalize_email

def test_email() -> None:
    assert normalize_email("  ADA@Example.COM ") == "ada@example.com"
''',
    ),
    (
        "a02",
        '''
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

HASHER = PasswordHasher(time_cost=1, memory_cost=1024, parallelism=1)

def hash_password(password: str) -> str:
    return HASHER.hash(password)

def verify_password(password_hash: str, password: str) -> bool:
    try:
        return HASHER.verify(password_hash, password)
    except VerifyMismatchError, VerificationError, InvalidHashError:
        return False
''',
        '''
from checkpoint import hash_password, verify_password

def test_password() -> None:
    hashed = hash_password("correct horse battery staple")
    assert hashed.startswith("$argon2id$")
    assert verify_password(hashed, "correct horse battery staple")
    assert not verify_password(hashed, "wrong")
''',
    ),
    (
        "a03",
        '''
import hashlib
import secrets

def new_token() -> str:
    return secrets.token_urlsafe(32)

def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
''',
        '''
from checkpoint import new_token, token_hash

def test_tokens() -> None:
    token = new_token()
    assert token_hash(token) != token
    assert len(token_hash(token)) == 64
''',
    ),
    (
        "a04",
        '''
def reset_expired(expires_at: int, now: int) -> bool:
    return expires_at <= now
''',
        '''
from checkpoint import reset_expired

def test_expiry() -> None:
    assert reset_expired(100, 101)
    assert not reset_expired(101, 100)
''',
    ),
    (
        "a05",
        '''
def owns(row_user_id: int, session_user_id: int) -> bool:
    return row_user_id == session_user_id
''',
        '''
from checkpoint import owns

def test_ownership() -> None:
    assert owns(1, 1)
    assert not owns(1, 2)
''',
    ),
    (
        "a06",
        '''
import hmac

def csrf_ok(cookie: str | None, form: str | None, sid: str) -> bool:
    if not cookie or not form:
        return False
    if not hmac.compare_digest(cookie, form):
        return False
    return sid in {"anon", cookie}
''',
        '''
from checkpoint import csrf_ok

def test_csrf() -> None:
    assert csrf_ok("token", "token", "anon")
    assert not csrf_ok("token", "other", "anon")
    assert not csrf_ok(None, "token", "anon")
''',
    ),
    (
        "a07",
        '''
def security_headers() -> dict[str, str]:
    return {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "same-origin",
    }
''',
        '''
from checkpoint import security_headers

def test_headers() -> None:
    headers = security_headers()
    assert headers["X-Content-Type-Options"] == "nosniff"
''',
    ),
    (
        "a08",
        '''
def rate_limiter_ready() -> bool:
    return True
''',
        '''
from checkpoint import rate_limiter_ready

def test_rate_limit() -> None:
    assert rate_limiter_ready() is True
''',
    ),
]


def write_sequence(base: Path, steps: list[tuple[str, str, str]]) -> None:
    if base.exists():
        shutil.rmtree(base)
    base.mkdir(parents=True)

    cumulative: list[str] = []
    for name, code, test in steps:
        if code:
            cumulative.append(code.strip())

        directory = base / name
        (directory / "src").mkdir(parents=True)
        (directory / "tests").mkdir()
        source = "\n\n".join(cumulative) if cumulative else "VERSION = 0\n"
        (directory / "src" / "checkpoint.py").write_text(
            source + "\n", encoding="utf-8"
        )
        (directory / "tests" / "test_step.py").write_text(
            test.strip() + "\n" if test else "def test_placeholder() -> None:\n    pass\n",
            encoding="utf-8",
        )


def main() -> None:
    write_sequence(REFERENCE / "foundation-checkpoints", FOUNDATION)
    write_sequence(REFERENCE / "checkpoints", SINGLE)
    write_sequence(REFERENCE / "auth-checkpoints", AUTH)
    # a08 is the full auth app; the runner uses the reference suite instead of
    # the small probe above, but the directory still carries a marker test.
    print("checkpoints generated")


if __name__ == "__main__":
    main()
