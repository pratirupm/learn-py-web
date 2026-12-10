---
title: A task belongs to a user
description: Migrate the existing app to accounts without starting a second project.
---

Accounts are a schema change, not a new app. The same project gains a `users`
table and an owner on every task.

## New words

| Word | Meaning |
| --- | --- |
| owner | the user a row belongs to |
| foreign key | a column that points at another table's row |
| backfill | fill a new column for rows that already exist |
| batch migration | SQLite's rebuild of a table to enforce a new constraint |

## The migration

<!-- verify: migrations/versions/0002_users_and_owner.py -->
```python title="migrations/versions/0002_users_and_owner.py"
def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.Text(), nullable=False, unique=True),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("created_at", sa.Integer(), nullable=False),
    )

    op.add_column("tasks", sa.Column("user_id", sa.Integer(), nullable=True))

    connection = op.get_bind()
    task_count = connection.execute(sa.text("SELECT COUNT(*) FROM tasks")).scalar_one()
    if task_count:
        legacy_id = connection.execute(
            sa.text(
                "INSERT INTO users (email, password_hash, created_at) "
                "VALUES ('legacy@localhost', '!disabled', 0) RETURNING id"
            )
        ).scalar_one()
        connection.execute(
            sa.text("UPDATE tasks SET user_id = :user_id WHERE user_id IS NULL"),
            {"user_id": legacy_id},
        )

    with op.batch_alter_table("tasks", recreate="always") as batch:
        batch.alter_column("user_id", existing_type=sa.Integer(), nullable=False)
        batch.create_foreign_key(
            "fk_tasks_user_id", "users", ["user_id"], ["id"], ondelete="CASCADE"
        )
```

The migration creates the user table, adds a nullable owner, and gives existing
tasks to a disabled `legacy@localhost` account. Then SQLite rebuilds the table
so `user_id` is required and points at a real user.

## The test

<!-- verify: tests/test_migrations.py -->
```python title="tests/test_migrations.py"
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
```

The test migrates to the old schema, inserts a task, and upgrades. The task is
still there, now owned by the legacy user.

## Claiming the old rows

The first real signup claims the legacy tasks:

<!-- verify: src/todo_web/services/auth.py -->
```python title="src/todo_web/services/auth.py"
    async def _claim_legacy_tasks(self, session: AsyncSession, user: User) -> None:
        count = await QUERIES["real_user_count"].execute(session)
        if count != 1:
            return
        legacy = await QUERIES["legacy_user"].execute(session)
        if legacy is None:
            return
        await QUERIES["move_tasks"].execute(
            session, new_user_id=user.id, old_user_id=legacy["id"]
        )
        await QUERIES["delete_user"].execute(session, user_id=legacy["id"])
        await session.commit()
```

A fresh database has no legacy user, so the method does nothing. A database with
old tasks gives them to the first account.

## Run it

```console
$ uv run pytest tests/test_migrations.py -q
..                                                                       [100%]
$ uv run alembic upgrade head
INFO  [alembic.runtime.migration] Running upgrade 0001 -> 0002, Add users and task ownership; backfill existing rows.
```

## Save this step

```console
$ git add .
$ git commit -m "Add users and task ownership with a migration"
```

Next, hash a password and create an account.

## Why not a second app

A second app would duplicate the models, the queries, and the tests. It would
also hide the most important production skill: changing a live schema without
losing rows. Keeping one app makes that skill part of the story.

The legacy user is a bridge. The first real account claims the old tasks, and
then the bridge is deleted. A fresh database never sees it.

## Check yourself

Run migration 0002 on a copy with three old tasks. Then run it again. Alembic
sees that the revision is already applied and does nothing. A migration must be
safe to re-run at the revision level, even though its body runs once.

The rollback drops the owner column and the users table. On a real database, take a backup before a schema change, even when the downgrade is written.

Next: [Passwords and signup](/learn-py-web/part-5/passwords-and-signup/).
