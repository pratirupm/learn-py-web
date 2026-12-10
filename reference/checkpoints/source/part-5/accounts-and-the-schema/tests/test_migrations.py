from __future__ import annotations

import os
import sqlite3
from contextlib import closing
from pathlib import Path

from alembic import command
from alembic.config import Config

APP_DIR = Path(__file__).resolve().parents[1]


def _config(path: Path) -> Config:
    config = Config(str(APP_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(APP_DIR / "migrations"))
    os.environ["DATABASE_PATH"] = str(path)
    return config


def test_0002_preserves_existing_tasks(tmp_path: Path) -> None:
    path = tmp_path / "old.db"
    config = _config(path)
    try:
        command.upgrade(config, "0001")
        with closing(sqlite3.connect(path)) as conn:
            conn.execute(
                "INSERT INTO tasks (title, category, done, created_at) "
                "VALUES ('old task', '', 0, 1)"
            )
            conn.commit()
        command.upgrade(config, "head")
        with closing(sqlite3.connect(path)) as conn:
            row = conn.execute(
                "SELECT u.email, t.title, t.user_id FROM tasks t JOIN users u ON u.id = t.user_id"
            ).fetchone()
        assert row == ("legacy@localhost", "old task", 1)
    finally:
        os.environ.pop("DATABASE_PATH", None)


def test_downgrade_drops_ownership(tmp_path: Path) -> None:
    path = tmp_path / "old.db"
    config = _config(path)
    try:
        command.upgrade(config, "head")
        command.downgrade(config, "0001")
        with closing(sqlite3.connect(path)) as conn:
            columns = {row[1] for row in conn.execute("PRAGMA table_info(tasks)").fetchall()}
        assert "user_id" not in columns
    finally:
        os.environ.pop("DATABASE_PATH", None)
