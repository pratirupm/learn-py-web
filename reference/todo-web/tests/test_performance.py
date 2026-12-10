from __future__ import annotations

from sqlalchemy import event, text

from todo_web.services import tasks as service


async def test_index_page_uses_two_queries(app, db_session, user) -> None:
    for index in range(5):
        await service.create_task(db_session, user_id=user.id, title=f"task {index}")

    statements: list[str] = []

    def record(conn, cursor, statement, params, context, executemany):  # type: ignore[no-untyped-def]
        statements.append(statement)

    event.listen(app.state.db.engine.sync_engine, "before_cursor_execute", record)
    try:
        await service.list_tasks(db_session, user_id=user.id)
        await service.task_counts(db_session, user_id=user.id)
    finally:
        event.remove(app.state.db.engine.sync_engine, "before_cursor_execute", record)

    assert len(statements) == 2


async def test_filter_query_uses_the_owner_index(db_session) -> None:
    result = await db_session.execute(
        text("EXPLAIN QUERY PLAN SELECT id FROM tasks WHERE user_id = 1 AND done = 0")
    )
    plan = " ".join(str(row) for row in result)
    assert "tasks_user_id_done" in plan
