"""AI 网关连接管理测试。"""

from __future__ import annotations

import pytest

from src.services.ai_gateway.client_identifier import AIClientContext
from src.services.ai_gateway.connection_manager import ConnectionLimitExceededError, ConnectionManager


@pytest.mark.asyncio
async def test_connection_manager_limits_and_releases_by_scope() -> None:
    manager = ConnectionManager(max_global=2, max_per_client_type=1, max_per_client=1, max_sse=1)
    ide = AIClientContext(
        client_id="client-a",
        client_type="ide_assistant",
        protocol_version="1.0.0",
        connection_mode="http",
        is_ai_client=True,
    )
    other_ide = AIClientContext(
        client_id="client-b",
        client_type="ide_assistant",
        protocol_version="1.0.0",
        connection_mode="http",
        is_ai_client=True,
    )

    await manager.acquire(ide)
    with pytest.raises(ConnectionLimitExceededError):
        await manager.acquire(ide)
    with pytest.raises(ConnectionLimitExceededError):
        await manager.acquire(other_ide)

    await manager.release(ide)
    await manager.acquire(other_ide)
    snapshot = manager.snapshot()
    assert snapshot["global"] == 1
    assert snapshot["by_client_type"]["ide_assistant"] == 1
    assert snapshot["by_client_id"]["client-b"] == 1


@pytest.mark.asyncio
async def test_connection_manager_sse_limit() -> None:
    manager = ConnectionManager(max_global=3, max_per_client_type=3, max_per_client=3, max_sse=1)
    sse = AIClientContext(
        client_id="client-a",
        client_type="ide_assistant",
        protocol_version="1.0.0",
        connection_mode="sse",
        is_ai_client=True,
    )

    await manager.acquire(sse)
    with pytest.raises(ConnectionLimitExceededError):
        await manager.acquire(sse)
