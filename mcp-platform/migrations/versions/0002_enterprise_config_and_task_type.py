"""Add enterprise config table and report task type.

Revision ID: 0002_enterprise_config_and_task_type
Revises: 0001_initial
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002_enterprise_config_and_task_type"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "enterprise_configs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("corp_id", sa.String(length=128), nullable=False),
        sa.Column("app_type", sa.String(length=16), nullable=False),
        sa.Column("app_key", sa.String(length=128), nullable=False),
        sa.Column("agent_id", sa.String(length=128), nullable=True),
        sa.Column("default_space_id", sa.String(length=128), nullable=True),
        sa.Column("archive_dir_path", sa.String(length=512), nullable=False),
        sa.Column("scope", sa.JSON(), nullable=False),
        sa.Column("suite_key", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_enterprise_config_corp_app", "enterprise_configs", ["corp_id", "app_type"])
    op.add_column(
        "report_tasks",
        sa.Column("task_type", sa.String(length=32), nullable=False, server_default="report"),
    )
    op.create_index("ix_report_tasks_task_type", "report_tasks", ["task_type"])


def downgrade() -> None:
    op.drop_index("ix_report_tasks_task_type", table_name="report_tasks")
    op.drop_column("report_tasks", "task_type")
    op.drop_index("ix_enterprise_config_corp_app", table_name="enterprise_configs")
    op.drop_table("enterprise_configs")