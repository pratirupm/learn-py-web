from __future__ import annotations

from sqlalchemy import event, text

from .conftest import auth_client


def test_signed_in_index_uses_a_small_number_of_queries(app, client) -> None:
    auth_client(client)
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
    assert len(statements) <= 5, statements


def test_owned_filter_query_uses_an_index(app, db) -> None:
    with db.engine.connect() as connection:
        plan = connection.execute(
            text(
                "EXPLAIN QUERY PLAN SELECT id FROM todos WHERE user_id = 1 AND done = 0"
            )
        ).all()

    rendered = " ".join(str(row) for row in plan)
    assert "todos_user_id" in rendered
