"""smart test center tables

Revision ID: 0004_smart_test_center
Revises: 0003_add_report_task_started_at
Create Date: 2026-05-21
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_smart_test_center"
down_revision: str | None = "0003_add_report_task_started_at"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JSON_TYPE = sa.JSON().with_variant(sa.Text(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "test_tasks",
        sa.Column("task_id", sa.String(64), primary_key=True),
        sa.Column("test_types", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("trigger_source", sa.String(32), nullable=False),
        sa.Column("source_type", sa.String(32), nullable=False),
        sa.Column("target_url", sa.String(2048)),
        sa.Column("local_file_path", sa.String(1024)),
        sa.Column("environment", sa.String(64), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("config", sa.JSON(), nullable=False),
        sa.Column("ai_config", sa.JSON(), nullable=False),
        sa.Column("report_profile", sa.String(32), nullable=False),
        sa.Column("push_enabled", sa.Boolean(), nullable=False),
        sa.Column("document_enabled", sa.Boolean(), nullable=False),
        sa.Column("created_by", sa.String(128), nullable=False),
        sa.Column("trace_id", sa.String(64)),
        sa.Column("parent_task_id", sa.String(64)),
        sa.Column("error_code", sa.String(64)),
        sa.Column("error_message", sa.String(1024)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_test_tasks_status", "test_tasks", ["status"])
    op.create_index("ix_test_tasks_parent_task_id", "test_tasks", ["parent_task_id"])
    op.create_index("ix_test_task_status_time", "test_tasks", ["status", "created_at"])

    op.create_table(
        "test_parsed_endpoints",
        sa.Column("endpoint_id", sa.String(64), primary_key=True),
        sa.Column("task_id", sa.String(64), sa.ForeignKey("test_tasks.task_id"), nullable=False),
        sa.Column("path", sa.String(1024), nullable=False),
        sa.Column("method", sa.String(16), nullable=False),
        sa.Column("operation_id", sa.String(256)),
        sa.Column("summary", sa.String(1024)),
        sa.Column("parameters", sa.JSON(), nullable=False),
        sa.Column("request_body_schema", sa.JSON(), nullable=False),
        sa.Column("response_schema", sa.JSON(), nullable=False),
        sa.Column("auth_required", sa.Boolean(), nullable=False),
        sa.Column("risk_level", sa.String(32), nullable=False),
        sa.Column("testable", sa.Boolean(), nullable=False),
        sa.Column("skip_reason", sa.String(1024)),
    )
    op.create_index("ix_test_parsed_endpoints_task_id", "test_parsed_endpoints", ["task_id"])

    op.create_table(
        "test_endpoint_dependencies",
        sa.Column("dependency_id", sa.String(64), primary_key=True),
        sa.Column("task_id", sa.String(64), sa.ForeignKey("test_tasks.task_id"), nullable=False),
        sa.Column("from_endpoint_id", sa.String(64)),
        sa.Column("to_endpoint_id", sa.String(64)),
        sa.Column("mapping", sa.JSON(), nullable=False),
        sa.Column("scenario_name", sa.String(256)),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("source", sa.String(32), nullable=False),
    )
    op.create_index("ix_test_endpoint_dependencies_task_id", "test_endpoint_dependencies", ["task_id"])

    op.create_table(
        "test_execution_results",
        sa.Column("result_id", sa.String(64), primary_key=True),
        sa.Column("task_id", sa.String(64), sa.ForeignKey("test_tasks.task_id"), nullable=False),
        sa.Column("endpoint_id", sa.String(64)),
        sa.Column("sequence_no", sa.Integer(), nullable=False),
        sa.Column("result_type", sa.String(32), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("request_summary", sa.JSON(), nullable=False),
        sa.Column("response_summary", sa.JSON(), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=False),
        sa.Column("retry_count", sa.Integer(), nullable=False),
        sa.Column("assertions", sa.JSON(), nullable=False),
        sa.Column("error_code", sa.String(64)),
        sa.Column("error_message", sa.String(1024)),
        sa.Column("screenshot_path", sa.String(1024)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_test_execution_results_task_id", "test_execution_results", ["task_id"])
    op.create_index("ix_test_execution_results_endpoint_id", "test_execution_results", ["endpoint_id"])

    op.create_table(
        "test_performance_metrics",
        sa.Column("metrics_id", sa.String(64), primary_key=True),
        sa.Column("task_id", sa.String(64), sa.ForeignKey("test_tasks.task_id"), nullable=False),
        sa.Column("endpoint_id", sa.String(64)),
        sa.Column("qps", sa.Float(), nullable=False),
        sa.Column("rt_avg_ms", sa.Float(), nullable=False),
        sa.Column("rt_min_ms", sa.Float(), nullable=False),
        sa.Column("rt_max_ms", sa.Float(), nullable=False),
        sa.Column("latency_avg_ms", sa.Float(), nullable=False),
        sa.Column("tp90_ms", sa.Float(), nullable=False),
        sa.Column("tp95_ms", sa.Float(), nullable=False),
        sa.Column("tp99_ms", sa.Float(), nullable=False),
        sa.Column("success_rate", sa.Float(), nullable=False),
        sa.Column("error_rate", sa.Float(), nullable=False),
        sa.Column("throughput_bytes_per_sec", sa.Float(), nullable=False),
        sa.Column("sample_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_test_performance_metrics_task_id", "test_performance_metrics", ["task_id"])

    op.create_table(
        "test_ui_scenarios",
        sa.Column("scenario_id", sa.String(64), primary_key=True),
        sa.Column("task_id", sa.String(64), sa.ForeignKey("test_tasks.task_id"), nullable=False),
        sa.Column("page_url", sa.String(2048), nullable=False),
        sa.Column("requirement_text", sa.Text(), nullable=False),
        sa.Column("steps", sa.JSON(), nullable=False),
        sa.Column("ai_generated", sa.Boolean(), nullable=False),
        sa.Column("review_status", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_test_ui_scenarios_task_id", "test_ui_scenarios", ["task_id"])

    op.create_table(
        "test_ai_analysis_logs",
        sa.Column("analysis_id", sa.String(64), primary_key=True),
        sa.Column("task_id", sa.String(64), sa.ForeignKey("test_tasks.task_id"), nullable=False),
        sa.Column("analysis_type", sa.String(64), nullable=False),
        sa.Column("prompt_template", sa.String(128)),
        sa.Column("input_summary", sa.JSON(), nullable=False),
        sa.Column("output_content", sa.Text(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("error_message", sa.String(1024)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_test_ai_analysis_logs_task_id", "test_ai_analysis_logs", ["task_id"])

    op.create_table(
        "test_reports",
        sa.Column("report_id", sa.String(64), primary_key=True),
        sa.Column("task_id", sa.String(64), sa.ForeignKey("test_tasks.task_id"), nullable=False),
        sa.Column("report_title", sa.String(256), nullable=False),
        sa.Column("report_mode", sa.String(32), nullable=False),
        sa.Column("content_markdown", sa.Text(), nullable=False),
        sa.Column("summary", sa.JSON(), nullable=False),
        sa.Column("local_path", sa.String(1024)),
        sa.Column("online_doc_platform", sa.String(32)),
        sa.Column("online_doc_id", sa.String(128)),
        sa.Column("online_doc_url", sa.String(2048)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_test_reports_task_id", "test_reports", ["task_id"])

    op.create_table(
        "test_report_deliveries",
        sa.Column("delivery_id", sa.String(64), primary_key=True),
        sa.Column("report_id", sa.String(64), sa.ForeignKey("test_reports.report_id"), nullable=False),
        sa.Column("platform", sa.String(32), nullable=False),
        sa.Column("delivery_type", sa.String(32), nullable=False),
        sa.Column("target", sa.String(1024), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("message_id", sa.String(128)),
        sa.Column("doc_url", sa.String(2048)),
        sa.Column("error_message", sa.String(1024)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_test_report_deliveries_report_id", "test_report_deliveries", ["report_id"])

    op.create_table(
        "test_schedules",
        sa.Column("schedule_id", sa.String(64), primary_key=True),
        sa.Column("name", sa.String(256), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("cron_expression", sa.String(128), nullable=False),
        sa.Column("test_config", sa.JSON(), nullable=False),
        sa.Column("last_task_id", sa.String(64)),
        sa.Column("last_status", sa.String(32)),
        sa.Column("next_run_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    for table in [
        "test_schedules",
        "test_report_deliveries",
        "test_reports",
        "test_ai_analysis_logs",
        "test_ui_scenarios",
        "test_performance_metrics",
        "test_execution_results",
        "test_endpoint_dependencies",
        "test_parsed_endpoints",
        "test_tasks",
    ]:
        op.drop_table(table)
