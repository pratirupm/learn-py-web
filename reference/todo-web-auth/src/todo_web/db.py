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

    def list_todos(
        self, user_id: int, done: int | None
    ) -> Iterable[dict[str, Any]]: ...

    def count_todos(self, user_id: int, done: int | None) -> int: ...

    def todo_counts(self, user_id: int) -> dict[str, Any]: ...

    def get_todo(self, todo_id: int, user_id: int) -> dict[str, Any] | None: ...

    def create_todo(
        self, user_id: int, title: str, category: str, created_at: int
    ) -> int: ...

    def toggle_todo(self, todo_id: int, user_id: int) -> int: ...

    def delete_todo(self, todo_id: int, user_id: int) -> int: ...

    def update_todo(
        self, todo_id: int, user_id: int, title: str, category: str
    ) -> int: ...

    def create_user(self, email: str, password_hash: str, created_at: int) -> int: ...

    def user_by_email(self, email: str) -> dict[str, Any] | None: ...

    def user_by_id(self, user_id: int) -> dict[str, Any] | None: ...

    def update_user_password(self, user_id: int, password_hash: str) -> int: ...

    def create_session(
        self,
        user_id: int,
        token_hash: str,
        created_at: int,
        expires_at: int,
    ) -> int: ...

    def session_by_hash(self, token_hash: str) -> dict[str, Any] | None: ...

    def delete_session(self, token_hash: str) -> int: ...

    def delete_user_sessions(self, user_id: int) -> int: ...

    def delete_expired_sessions(self, now: int) -> int: ...

    def create_reset(
        self,
        user_id: int,
        token_hash: str,
        created_at: int,
        expires_at: int,
    ) -> int: ...

    def reset_by_hash(self, token_hash: str) -> dict[str, Any] | None: ...

    def consume_reset(self, reset_id: int, used_at: int, now: int) -> int: ...

    def invalidate_user_resets(self, user_id: int, now: int) -> int: ...

    def mark_reset_used(self, reset_id: int, used_at: int) -> int: ...

    def delete_expired_resets(self, now: int) -> int: ...


def _configure_sqlite(engine: Engine) -> None:
    @event.listens_for(engine, "connect")
    def set_sqlite_pragmas(dbapi_connection: Any, _connection_record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()


def initialize_schema(engine: Engine) -> None:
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
        self.module = module
        self.queries: Queries = cast(Queries, module)

    def transaction(self):
        return self.module.transaction()

    def close(self) -> None:
        self.engine.dispose()
