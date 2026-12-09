from __future__ import annotations

from sqlalchemy import event, text


def test_index_page_uses_few_queries(app, client) -> None:
    engine = app.extensions["db"].engine
    statements: list[str] = []

    @event.listens_for(engine, "before_cursor_execute")
    def record(conn, cursor, statement, parameters, context, executemany) -> None:
        statements.append(statement)

    try:
        response = client.get("/")
    finally:
        event.remove(engine, "before_cursor_execute", record)

    assert response.status_code == 200
    assert len(statements) <= 3, statements


def test_filter_query_uses_the_done_index(db) -> None:
    with db.engine.connect() as connection:
        plan = connection.execute(
            text("EXPLAIN QUERY PLAN SELECT id FROM todos WHERE done = 0")
        ).all()

    rendered = " ".join(str(row) for row in plan)
    assert "todos_done" in rendered
