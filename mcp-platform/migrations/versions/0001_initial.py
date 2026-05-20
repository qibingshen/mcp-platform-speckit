"""Alembic initial migration：创建 audit_logs、report_tasks、conversation_sessions、robot_messages 四张表。

Revision ID: 0001_initial
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "audit_logs",
        sa.Column("log_id", sa.String(64), primary_key=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("level", sa.String(16), nullable=False),
        sa.Column("module", sa.String(64), nullable=False, index=True),
        sa.Column("platform", sa.String(16), nullable=False, index=True),
        sa.Column("corp_id", sa.String(128), nullable=True, index=True),
        sa.Column("app_key", sa.String(128), nullable=True),
        sa.Column("trace_id", sa.String(64), nullable=True, index=True),
        sa.Column("operation_type", sa.String(64), nullable=False),
        sa.Column("target_id", sa.String(128), nullable=True),
        sa.Column("operator_id", sa.String(128), nullable=True),
        sa.Column("result", sa.String(16), nullable=False),
        sa.Column("error_code", sa.String(64), nullable=True),
        sa.Column("duration_ms", sa.Integer, nullable=True),
        sa.Column("payload", sa.JSON, nullable=True),
    )

    op.create_table(
        "report_tasks",
        sa.Column("task_id", sa.String(64), primary_key=True),
        sa.Column("platform", sa.String(16), nullable=False, index=True),
        sa.Column("corp_id", sa.String(128), nullable=False, index=True),
        sa.Column("template_id", sa.String(64), nullable=False),
        sa.Column("data_source_type", sa.String(32), nullable=False),
        sa.Column("data_source_config", sa.JSON, nullable=False),
        sa.Column("target_dir_path", sa.String(512), nullable=False),
        sa.Column("report_title", sa.String(512), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, index=True),
        sa.Column("output_doc_id", sa.String(128), nullable=True),
        sa.Column("output_doc_url", sa.String(1024), nullable=True),
        sa.Column("error_code", sa.String(64), nullable=True),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("triggered_by", sa.String(128), nullable=False),
        sa.Column("trace_id", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "conversation_sessions",
        sa.Column("session_id", sa.String(128), primary_key=True),
        sa.Column("platform", sa.String(16), nullable=False, index=True),
        sa.Column("corp_id", sa.String(128), nullable=False),
        sa.Column("group_id", sa.String(128), nullable=False),
        sa.Column("user_id", sa.String(128), nullable=False),
        sa.Column("fsm_state", sa.String(32), nullable=False),
        sa.Column("current_intent", sa.String(64), nullable=True),
        sa.Column("current_turns", sa.Integer, nullable=False, default=0),
        sa.Column("collected_params", sa.JSON, nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_active_at", sa.DateTime(timezone=True), nullable=False, index=True),
    )

    op.create_table(
        "robot_messages",
        sa.Column("message_id", sa.String(128), primary_key=True),
        sa.Column("session_id", sa.String(128),
                  sa.ForeignKey("conversation_sessions.session_id"), nullable=False, index=True),
        sa.Column("platform", sa.String(16), nullable=False),
        sa.Column("corp_id", sa.String(128), nullable=False),
        sa.Column("group_id", sa.String(128), nullable=False),
        sa.Column("sender_id", sa.String(128), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("direction", sa.String(16), nullable=False, index=True),
        sa.Column("matched_command", sa.String(64), nullable=True),
        sa.Column("execution_result", sa.JSON, nullable=True),
        sa.Column("speech_channel", sa.String(16), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, index=True),
    )


def downgrade() -> None:
    op.drop_table("robot_messages")
    op.drop_table("conversation_sessions")
    op.drop_table("report_tasks")
    op.drop_table("audit_logs")
