"""The SQLite connection and the SQL functions loaded by PugSQL."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any, Protocol, cast

import pugsql
from sqlalchemy import Engine, create_engine, event

SQL_DIR = Path(__file__).parent / "sql"
SCHEMA_PATH = SQL_DIR / "schema.sql"
QUERY_DIR = SQL_DIR / "queries"


class Queries(Protocol):
    """The typed surface of the SQL functions in ``sql/queries``."""

    def list_todos(self, done: int | None) -> Iterable[dict[str, Any]]: ...

    def count_todos(self, done: int | None) -> int: ...

    def todo_counts(self) -> dict[str, Any]: ...

    def get_todo(self, todo_id: int) -> dict[str, Any] | None: ...

    def create_todo(self, title: str, category: str, created_at: int) -> int: ...

    def toggle_todo(self, todo_id: int) -> int: ...

    def delete_todo(self, todo_id: int) -> int: ...

    def update_todo(self, todo_id: int, title: str, category: str) -> int: ...


def _configure_sqlite(engine: Engine) -> None:
    @event.listens_for(engine, "connect")
    def set_sqlite_pragmas(dbapi_connection: Any, _connection_record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()


def initialize_schema(engine: Engine) -> None:
    """Create the tables if they do not exist yet."""

    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    raw = engine.raw_connection()
    try:
        driver_connection = raw.driver_connection
        assert driver_connection is not None
        driver_connection.executescript(schema)
        raw.commit()
    finally:
        raw.close()


class Database:
    """Owns the SQLAlchemy engine and the compiled PugSQL module."""

    def __init__(self, path: Path | str) -> None:
        database_path = Path(path)
        self.engine = create_engine(
            f"sqlite:///{database_path.as_posix()}",
            connect_args={"check_same_thread": False, "timeout": 5},
        )
        _configure_sqlite(self.engine)
        initialize_schema(self.engine)

        module = pugsql.module(str(QUERY_DIR))
        module.setengine(self.engine)
        self.queries: Queries = cast(Queries, module)

    def close(self) -> None:
        self.engine.dispose()
