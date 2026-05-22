"""智能测试中心 ORM 模型。"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.storage.database import Base


class TestTaskStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    PAUSED = "paused"
    TERMINATED = "terminated"
    COMPLETED = "completed"
    FAILED = "failed"
    SCHEDULED = "scheduled"


class TestTask(Base):
    __tablename__ = "test_tasks"

    task_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    test_types: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default=TestTaskStatus.PENDING.value, nullable=False, index=True)
    trigger_source: Mapped[str] = mapped_column(String(32), default="mcp", nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), default="url", nullable=False)
    target_url: Mapped[str | None] = mapped_column(String(2048))
    local_file_path: Mapped[str | None] = mapped_column(String(1024))
    environment: Mapped[str] = mapped_column(String(64), default="test", nullable=False)
    enabled: Mapped[bool] = mapped_column(default=True, nullable=False)
    config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    ai_config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    report_profile: Mapped[str] = mapped_column(String(32), default="brief", nullable=False)
    push_enabled: Mapped[bool] = mapped_column(default=False, nullable=False)
    document_enabled: Mapped[bool] = mapped_column(default=False, nullable=False)
    created_by: Mapped[str] = mapped_column(String(128), default="mcp:unknown", nullable=False)
    trace_id: Mapped[str | None] = mapped_column(String(64))
    parent_task_id: Mapped[str | None] = mapped_column(String(64), index=True)
    error_code: Mapped[str | None] = mapped_column(String(64))
    error_message: Mapped[str | None] = mapped_column(String(1024))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False
    )

    __table_args__ = (Index("ix_test_task_status_time", "status", "created_at"),)


class ParsedEndpoint(Base):
    __tablename__ = "test_parsed_endpoints"

    endpoint_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    task_id: Mapped[str] = mapped_column(ForeignKey("test_tasks.task_id"), index=True, nullable=False)
    path: Mapped[str] = mapped_column(String(1024), nullable=False)
    method: Mapped[str] = mapped_column(String(16), nullable=False)
    operation_id: Mapped[str | None] = mapped_column(String(256))
    summary: Mapped[str | None] = mapped_column(String(1024))
    parameters: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    request_body_schema: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    response_schema: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    auth_required: Mapped[bool] = mapped_column(default=False, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(32), default="read", nullable=False)
    testable: Mapped[bool] = mapped_column(default=True, nullable=False)
    skip_reason: Mapped[str | None] = mapped_column(String(1024))


class EndpointDependency(Base):
    __tablename__ = "test_endpoint_dependencies"

    dependency_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    task_id: Mapped[str] = mapped_column(ForeignKey("test_tasks.task_id"), index=True, nullable=False)
    from_endpoint_id: Mapped[str | None] = mapped_column(String(64))
    to_endpoint_id: Mapped[str | None] = mapped_column(String(64))
    mapping: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    scenario_name: Mapped[str | None] = mapped_column(String(256))
    confidence: Mapped[float] = mapped_column(default=0.0, nullable=False)
    source: Mapped[str] = mapped_column(String(32), default="ai", nullable=False)


class TestExecutionResult(Base):
    __tablename__ = "test_execution_results"

    result_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    task_id: Mapped[str] = mapped_column(ForeignKey("test_tasks.task_id"), index=True, nullable=False)
    endpoint_id: Mapped[str | None] = mapped_column(String(64), index=True)
    sequence_no: Mapped[int] = mapped_column(default=0, nullable=False)
    result_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    request_summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    response_summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    duration_ms: Mapped[int] = mapped_column(default=0, nullable=False)
    retry_count: Mapped[int] = mapped_column(default=0, nullable=False)
    assertions: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(64))
    error_message: Mapped[str | None] = mapped_column(String(1024))
    screenshot_path: Mapped[str | None] = mapped_column(String(1024))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )


class PerformanceMetrics(Base):
    __tablename__ = "test_performance_metrics"

    metrics_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    task_id: Mapped[str] = mapped_column(ForeignKey("test_tasks.task_id"), index=True, nullable=False)
    endpoint_id: Mapped[str | None] = mapped_column(String(64))
    qps: Mapped[float] = mapped_column(default=0.0, nullable=False)
    rt_avg_ms: Mapped[float] = mapped_column(default=0.0, nullable=False)
    rt_min_ms: Mapped[float] = mapped_column(default=0.0, nullable=False)
    rt_max_ms: Mapped[float] = mapped_column(default=0.0, nullable=False)
    latency_avg_ms: Mapped[float] = mapped_column(default=0.0, nullable=False)
    tp90_ms: Mapped[float] = mapped_column(default=0.0, nullable=False)
    tp95_ms: Mapped[float] = mapped_column(default=0.0, nullable=False)
    tp99_ms: Mapped[float] = mapped_column(default=0.0, nullable=False)
    success_rate: Mapped[float] = mapped_column(default=0.0, nullable=False)
    error_rate: Mapped[float] = mapped_column(default=0.0, nullable=False)
    throughput_bytes_per_sec: Mapped[float] = mapped_column(default=0.0, nullable=False)
    sample_count: Mapped[int] = mapped_column(default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )


class UIAutomationScenario(Base):
    __tablename__ = "test_ui_scenarios"

    scenario_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    task_id: Mapped[str] = mapped_column(ForeignKey("test_tasks.task_id"), index=True, nullable=False)
    page_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    requirement_text: Mapped[str] = mapped_column(Text, nullable=False)
    steps: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    ai_generated: Mapped[bool] = mapped_column(default=True, nullable=False)
    review_status: Mapped[str] = mapped_column(String(32), default="generated", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )


class AIAnalysisLog(Base):
    __tablename__ = "test_ai_analysis_logs"

    analysis_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    task_id: Mapped[str] = mapped_column(ForeignKey("test_tasks.task_id"), index=True, nullable=False)
    analysis_type: Mapped[str] = mapped_column(String(64), nullable=False)
    prompt_template: Mapped[str | None] = mapped_column(String(128))
    input_summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    output_content: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="completed", nullable=False)
    error_message: Mapped[str | None] = mapped_column(String(1024))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )


class TestReport(Base):
    __tablename__ = "test_reports"

    report_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    task_id: Mapped[str] = mapped_column(ForeignKey("test_tasks.task_id"), index=True, nullable=False)
    report_title: Mapped[str] = mapped_column(String(256), nullable=False)
    report_mode: Mapped[str] = mapped_column(String(32), default="brief", nullable=False)
    content_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    local_path: Mapped[str | None] = mapped_column(String(1024))
    online_doc_platform: Mapped[str | None] = mapped_column(String(32))
    online_doc_id: Mapped[str | None] = mapped_column(String(128))
    online_doc_url: Mapped[str | None] = mapped_column(String(2048))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )


class ReportDeliveryRecord(Base):
    __tablename__ = "test_report_deliveries"

    delivery_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    report_id: Mapped[str] = mapped_column(ForeignKey("test_reports.report_id"), index=True, nullable=False)
    platform: Mapped[str] = mapped_column(String(32), nullable=False)
    delivery_type: Mapped[str] = mapped_column(String(32), nullable=False)
    target: Mapped[str] = mapped_column(String(1024), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    message_id: Mapped[str | None] = mapped_column(String(128))
    doc_url: Mapped[str | None] = mapped_column(String(2048))
    error_message: Mapped[str | None] = mapped_column(String(1024))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False
    )


class TestSchedule(Base):
    __tablename__ = "test_schedules"

    schedule_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    enabled: Mapped[bool] = mapped_column(default=True, nullable=False)
    cron_expression: Mapped[str] = mapped_column(String(128), nullable=False)
    test_config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    last_task_id: Mapped[str | None] = mapped_column(String(64))
    last_status: Mapped[str | None] = mapped_column(String(32))
    next_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False
    )
