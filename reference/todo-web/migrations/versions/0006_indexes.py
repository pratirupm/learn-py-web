"""Add indexes for the task filters.

Revision ID: 0006
Revises: 0005
"""

from __future__ import annotations

from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("tasks_user_id_done", "tasks", ["user_id", "done"])


def downgrade() -> None:
    op.drop_index("tasks_user_id_done", table_name="tasks")
