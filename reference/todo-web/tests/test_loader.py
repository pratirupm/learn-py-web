from pathlib import Path

import pytest

from todo_web.queries.loader import load_queries, parse_queries


def test_parses_named_queries_in_order() -> None:
    source = """
-- :name first :one
SELECT 1;

-- :name many :many
SELECT 2;
"""
    queries = parse_queries(source)
    assert list(queries) == ["first", "many"]
    assert queries["first"].mode == "one"
    assert queries["many"].sql == "SELECT 2;"


def test_rejects_duplicate_names(tmp_path: Path) -> None:
    (tmp_path / "a.sql").write_text("-- :name same :one\nSELECT 1;")
    (tmp_path / "b.sql").write_text("-- :name same :one\nSELECT 2;")
    with pytest.raises(ValueError, match="Duplicate"):
        load_queries(tmp_path)


async def test_execute_modes(db_session) -> None:
    from sqlalchemy import text

    await db_session.execute(text("CREATE TABLE IF NOT EXISTS demo (id INTEGER)"))
    await db_session.commit()
    one = parse_queries("-- :name one :one\nSELECT 1 AS value;")["one"]
    assert await one.execute(db_session) == {"value": 1}
    many = parse_queries("-- :name many :many\nSELECT 1 AS value UNION SELECT 2;")["many"]
    assert await many.execute(db_session) == [{"value": 1}, {"value": 2}]
    scalar = parse_queries("-- :name scalar :scalar\nSELECT 7;")["scalar"]
    assert await scalar.execute(db_session) == 7
    empty = parse_queries("-- :name empty :one\nSELECT 1 WHERE 0;")["empty"]
    assert await empty.execute(db_session) is None
    affected = parse_queries("-- :name affected :affected\nDELETE FROM demo;")["affected"]
    assert await affected.execute(db_session) == 0
