"""ReportTask ORM 模型。"""
from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import JSON, DateTime, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from src.storage.database import Base


class TaskStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskType(StrEnum):
    REPORT = "report"
    DOC_EXPORT = "doc_export"


class ReportTask(Base):
    __tablename__ = "report_tasks"

    task_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    task_type: Mapped[str] = mapped_column(String(32), default=TaskType.REPORT.value, nullable=False, index=True)
    platform: Mapped[str] = mapped_column(String(16), nullable=False)
    corp_id: Mapped[str] = mapped_column(String(128), nullable=False)
    template_id: Mapped[str] = mapped_column(String(64), nullable=False)
    data_source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    data_source_config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    target_dir_path: Mapped[str] = mapped_column(String(512), nullable=False)
    report_title: Mapped[str] = mapped_column(String(256), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default=TaskStatus.PENDING.value, nullable=False, index=True)
    output_doc_id: Mapped[str | None] = mapped_column(String(128))
    output_doc_url: Mapped[str | None] = mapped_column(String(1024))
    error_code: Mapped[str | None] = mapped_column(String(64))
    error_message: Mapped[str | None] = mapped_column(String(1024))
    triggered_by: Mapped[str] = mapped_column(String(128), default="mcp:unknown", nullable=False)
    trace_id: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        Index("ix_task_corp_status_time", "corp_id", "status", "created_at"),
    )
