"""AI 客户端会话、调用记录与统计聚合 ORM 模型。"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.storage.database import Base


class AIClientSession(Base):
	"""AI 客户端连接会话。"""

	__tablename__ = "ai_client_sessions"

	session_id: Mapped[str] = mapped_column(String(64), primary_key=True)
	client_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
	client_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
	connection_mode: Mapped[str] = mapped_column(String(32), nullable=False)
	protocol_version: Mapped[str] = mapped_column(String(32), nullable=False)
	authenticated: Mapped[bool] = mapped_column(default=False, nullable=False)
	auth_subject: Mapped[str | None] = mapped_column(String(128))
	started_at: Mapped[datetime] = mapped_column(
		DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False, index=True
	)
	last_seen_at: Mapped[datetime] = mapped_column(
		DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
	)
	status: Mapped[str] = mapped_column(String(16), default="active", nullable=False, index=True)
	reject_reason: Mapped[str | None] = mapped_column(String(128))


class AIClientInvocationRecord(Base):
	"""外部 AI 客户端工具调用记录。"""

	__tablename__ = "ai_client_invocation_records"

	invocation_id: Mapped[str] = mapped_column(String(64), primary_key=True)
	trace_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
	session_id: Mapped[str | None] = mapped_column(String(64), index=True)
	client_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
	client_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
	tool_family: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
	connection_mode: Mapped[str] = mapped_column(String(32), nullable=False)
	protocol_version: Mapped[str] = mapped_column(String(32), nullable=False)
	capability_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
	capability_group: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
	request_status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
	started_at: Mapped[datetime] = mapped_column(
		DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False, index=True
	)
	finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
	duration_ms: Mapped[int | None] = mapped_column(Integer)
	error_code: Mapped[str | None] = mapped_column(String(64))
	error_message: Mapped[str | None] = mapped_column(String(256))
	request_summary: Mapped[dict[str, Any] | None] = mapped_column(JSON)
	response_summary: Mapped[dict[str, Any] | None] = mapped_column(JSON)

	__table_args__ = (
		Index("ix_ai_invocation_client_time", "client_type", "started_at"),
		Index("ix_ai_invocation_capability_time", "capability_group", "started_at"),
	)


class ClientUsageAggregate(Base):
	"""AI 客户端调用聚合统计缓存。"""

	__tablename__ = "ai_client_usage_aggregates"

	aggregate_id: Mapped[str] = mapped_column(String(64), primary_key=True)
	time_bucket: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
	client_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
	client_id: Mapped[str | None] = mapped_column(String(128), index=True)
	capability_group: Mapped[str | None] = mapped_column(String(32), index=True)
	capability_name: Mapped[str | None] = mapped_column(String(128), index=True)
	total_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
	success_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
	failure_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
	rate_limited_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
	p95_duration_ms: Mapped[int | None] = mapped_column(Integer)
