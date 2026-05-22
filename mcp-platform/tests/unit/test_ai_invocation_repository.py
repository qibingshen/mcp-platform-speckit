"""AI 客户端调用记录 ORM 与仓储测试。"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from src.domain.models.ai_client import AIClientInvocationRecord, AIClientSession, ClientUsageAggregate
from src.storage.ai_client_repository import AIClientRepository
from src.storage.database import create_all, init_engine


@pytest.mark.asyncio
async def test_ai_client_orm_models_can_be_persisted() -> None:
    init_engine("sqlite+aiosqlite:///:memory:")
    await create_all()

    repo = AIClientRepository()
    await repo.append_invocation(
        invocation_id="inv-orm-1",
        trace_id="trace-orm-1",
        client_id="generic_mcp_ide",
        client_type="ide_assistant",
        tool_family="generic_mcp",
        connection_mode="http",
        protocol_version="1.0.0",
        capability_name="document.create",
        capability_group="document",
        request_status="succeeded",
        started_at=datetime.now(UTC),
        duration_ms=12,
    )

    rows = await repo.query_invocations(client_type="ide_assistant", limit=10)
    assert rows[0].invocation_id == "inv-orm-1"
    assert rows[0].client_type == "ide_assistant"


def test_ai_client_model_table_names_are_stable() -> None:
    assert AIClientSession.__tablename__ == "ai_client_sessions"
    assert AIClientInvocationRecord.__tablename__ == "ai_client_invocation_records"
    assert ClientUsageAggregate.__tablename__ == "ai_client_usage_aggregates"


@pytest.mark.asyncio
async def test_query_statistics_groups_by_client_type_and_capability() -> None:
    init_engine("sqlite+aiosqlite:///:memory:")
    await create_all()

    repo = AIClientRepository()
    for index in range(3):
        await repo.append_invocation(
            invocation_id=f"inv-stat-{index}",
            trace_id=f"trace-stat-{index}",
            client_id="generic_mcp_ide",
            client_type="ide_assistant",
            tool_family="generic_mcp",
            connection_mode="http",
            protocol_version="1.0.0",
            capability_name="test.run",
            capability_group="test",
            request_status="succeeded",
            started_at=datetime.now(UTC),
            duration_ms=10 + index,
        )

    stats = await repo.query_statistics(bucket="hour", client_type="ide_assistant")
    assert stats[0]["client_type"] == "ide_assistant"
    assert stats[0]["capability_group"] == "test"
    assert stats[0]["total_count"] == 3


@pytest.mark.asyncio
async def test_query_invocations_filters_by_client_capability_status_and_time_range() -> None:
    init_engine("sqlite+aiosqlite:///:memory:")
    await create_all()

    repo = AIClientRepository()
    earlier = datetime(2026, 5, 1, 9, 0, tzinfo=UTC)
    later = datetime(2026, 5, 1, 10, 0, tzinfo=UTC)
    await repo.append_invocation(
        invocation_id="inv-filter-1",
        trace_id="trace-filter-1",
        client_id="client-a",
        client_type="ide_assistant",
        tool_family="generic_mcp",
        connection_mode="http",
        protocol_version="1.0.0",
        capability_name="document.create",
        capability_group="document",
        request_status="succeeded",
        started_at=earlier,
    )
    await repo.append_invocation(
        invocation_id="inv-filter-2",
        trace_id="trace-filter-2",
        client_id="client-b",
        client_type="local_cli",
        tool_family="generic_mcp",
        connection_mode="http",
        protocol_version="1.0.0",
        capability_name="test.run",
        capability_group="test",
        request_status="rejected",
        started_at=later,
    )

    rows = await repo.query_invocations(
        client_type="ide_assistant",
        client_id="client-a",
        capability_group="document",
        status="succeeded",
        started_at_from=datetime(2026, 5, 1, 8, 0, tzinfo=UTC),
        started_at_to=datetime(2026, 5, 1, 9, 30, tzinfo=UTC),
    )

    assert [row.invocation_id for row in rows] == ["inv-filter-1"]
