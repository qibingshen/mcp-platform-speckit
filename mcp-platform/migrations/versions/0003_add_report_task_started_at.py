"""Add started_at to report tasks.

Revision ID: 0003_add_report_task_started_at
Revises: 0002_enterprise_config_and_task_type
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0003_add_report_task_started_at"
down_revision = "0002_enterprise_config_and_task_type"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("report_tasks", sa.Column("started_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("report_tasks", "started_at")