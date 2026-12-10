"""Add users and task ownership; backfill existing rows.

Revision ID: 0002
Revises: 0001
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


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


def downgrade() -> None:
    with op.batch_alter_table("tasks", recreate="always") as batch:
        batch.drop_constraint("fk_tasks_user_id", type_="foreignkey")
        batch.drop_column("user_id")
    op.drop_table("users")
