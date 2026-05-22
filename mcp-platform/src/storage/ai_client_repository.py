"""AI 客户端调用记录仓储。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import case, func, select

from src.domain.models.ai_client import AIClientInvocationRecord
from src.storage.database import session_scope


class AIClientRepository:
	"""AI 客户端调用记录追加写入与查询。"""

	async def append_invocation(
		self,
		*,
		invocation_id: str,
		trace_id: str,
		client_id: str,
		client_type: str,
		tool_family: str,
		connection_mode: str,
		protocol_version: str,
		capability_name: str,
		capability_group: str,
		request_status: str,
		started_at: datetime,
		session_id: str | None = None,
		finished_at: datetime | None = None,
		duration_ms: int | None = None,
		error_code: str | None = None,
		error_message: str | None = None,
		request_summary: dict[str, Any] | None = None,
		response_summary: dict[str, Any] | None = None,
	) -> str:
		record = AIClientInvocationRecord(
			invocation_id=invocation_id,
			trace_id=trace_id,
			session_id=session_id,
			client_id=client_id,
			client_type=client_type,
			tool_family=tool_family,
			connection_mode=connection_mode,
			protocol_version=protocol_version,
			capability_name=capability_name,
			capability_group=capability_group,
			request_status=request_status,
			started_at=started_at,
			finished_at=finished_at,
			duration_ms=duration_ms,
			error_code=error_code,
			error_message=error_message,
			request_summary=request_summary,
			response_summary=response_summary,
		)
		async with session_scope() as session:
			session.add(record)
		return invocation_id

	async def query_invocations(
		self,
		*,
		client_type: str | None = None,
		client_id: str | None = None,
		capability_group: str | None = None,
		capability_name: str | None = None,
		status: str | None = None,
		started_at_from: datetime | None = None,
		started_at_to: datetime | None = None,
		limit: int = 50,
	) -> list[AIClientInvocationRecord]:
		stmt = select(AIClientInvocationRecord).order_by(AIClientInvocationRecord.started_at.desc()).limit(limit)
		if client_type:
			stmt = stmt.where(AIClientInvocationRecord.client_type == client_type)
		if client_id:
			stmt = stmt.where(AIClientInvocationRecord.client_id == client_id)
		if capability_group:
			stmt = stmt.where(AIClientInvocationRecord.capability_group == capability_group)
		if capability_name:
			stmt = stmt.where(AIClientInvocationRecord.capability_name == capability_name)
		if status:
			stmt = stmt.where(AIClientInvocationRecord.request_status == status)
		if started_at_from:
			stmt = stmt.where(AIClientInvocationRecord.started_at >= started_at_from)
		if started_at_to:
			stmt = stmt.where(AIClientInvocationRecord.started_at <= started_at_to)
		async with session_scope() as session:
			result = await session.execute(stmt)
			return list(result.scalars().all())

	async def query_statistics(self, *, bucket: str, client_type: str | None = None) -> list[dict[str, Any]]:
		if bucket not in {"hour", "day"}:
			raise ValueError("bucket must be hour or day")
		stmt = select(
			AIClientInvocationRecord.client_type,
			AIClientInvocationRecord.capability_group,
			func.count().label("total_count"),
			func.sum(case((AIClientInvocationRecord.request_status == "succeeded", 1), else_=0)).label("success_count"),
		).group_by(AIClientInvocationRecord.client_type, AIClientInvocationRecord.capability_group)
		if client_type:
			stmt = stmt.where(AIClientInvocationRecord.client_type == client_type)
		async with session_scope() as session:
			rows = (await session.execute(stmt)).all()
		return [
			{
				"client_type": row.client_type,
				"capability_group": row.capability_group,
				"total_count": row.total_count,
				"success_count": row.success_count or 0,
			}
			for row in rows
		]
