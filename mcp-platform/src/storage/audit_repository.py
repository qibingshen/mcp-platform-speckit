"""AuditLog 仓储（追加写入 + retention 清理）。"""
from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import text

from src.core.tracing import get_trace_id
from src.domain.models.audit_log import AuditLog
from src.storage.database import session_scope


class AuditRepository:
    @staticmethod
    async def append(
        *,
        module: str,
        platform: str,
        corp_id: str,
        operation_type: str,
        result: str = "success",
        target_id: str | None = None,
        operator_id: str | None = None,
        payload: dict[str, Any] | None = None,
        error_code: str | None = None,
        duration_ms: int | None = None,
        level: str = "INFO",
    ) -> str:
        log_id = uuid.uuid4().hex
        log = AuditLog(
            log_id=log_id,
            timestamp=datetime.now(UTC),
            level=level,
            module=module,
            platform=platform,
            corp_id=corp_id,
            trace_id=get_trace_id(),
            operation_type=operation_type,
            target_id=target_id,
            result=result,
            operator_id=operator_id,
            payload=payload,
            error_code=error_code,
            duration_ms=duration_ms,
        )
        async with session_scope() as session:
            session.add(log)
        return log_id

    @staticmethod
    async def cleanup(retention_days: int) -> int:
        """按 retention_days 删除超期记录（绕过 ORM event 拦截，使用 raw SQL）。"""
        cutoff = datetime.now(UTC) - timedelta(days=retention_days)
        async with session_scope() as session:
            result = await session.execute(
                text("DELETE FROM audit_logs WHERE timestamp < :cutoff"),
                {"cutoff": cutoff},
            )
            return result.rowcount or 0
