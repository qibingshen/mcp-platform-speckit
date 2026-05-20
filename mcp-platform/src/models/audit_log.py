"""AuditLog ORM 模型（追加写入，禁止 UPDATE/DELETE）。"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Index, Integer, String, event
from sqlalchemy.orm import Mapped, mapped_column

from src.storage.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    log_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False, index=True
    )
    level: Mapped[str] = mapped_column(String(16), default="INFO", nullable=False)
    module: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    platform: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    corp_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    trace_id: Mapped[str | None] = mapped_column(String(64), index=True)
    operation_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    target_id: Mapped[str | None] = mapped_column(String(128))
    result: Mapped[str] = mapped_column(String(16), default="success", nullable=False)
    operator_id: Mapped[str | None] = mapped_column(String(128))
    payload: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    error_code: Mapped[str | None] = mapped_column(String(64))
    duration_ms: Mapped[int | None] = mapped_column(Integer)

    __table_args__ = (
        Index("ix_audit_corp_time", "corp_id", "timestamp"),
        Index("ix_audit_module_time", "module", "timestamp"),
    )


# 拦截 UPDATE/DELETE（防篡改，SQLite/PostgreSQL 通用）
@event.listens_for(AuditLog, "before_update", propagate=True)
def _block_update(_mapper, _connection, _target):
    raise RuntimeError("AuditLog 为只读追加表，禁止 UPDATE")


@event.listens_for(AuditLog, "before_delete", propagate=True)
def _block_delete(_mapper, _connection, _target):
    raise RuntimeError("AuditLog 为只读追加表，禁止 DELETE（清理须使用 raw SQL 按 retention 策略执行）")
