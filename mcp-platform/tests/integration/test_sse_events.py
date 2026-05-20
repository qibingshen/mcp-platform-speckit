"""MCP SSE 事件流集成测试。"""
from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest
from fastapi.responses import JSONResponse, StreamingResponse

from src.container import set_container
from src.core.config import AppConfig, DingTalkConfig, GlobalSettings
from src.router.mcp_router import broadcast_sse, events


class FakeRequest:
    async def is_disconnected(self) -> bool:
        return True


def _container(max_connections: int = 2, subscribers: list | None = None) -> list:
    queues = subscribers if subscribers is not None else []
    config = AppConfig(
        dingtalk=[DingTalkConfig(corp_id="corp", app_key="k", app_secret="s")],
        global_settings=GlobalSettings(sse_max_connections=max_connections),
    )
    set_container(SimpleNamespace(config=config, sse_subscribers=queues))
    return queues


@pytest.mark.asyncio
async def test_sse_connection_emits_ready_event():
    _container()
    response = await events(FakeRequest())
    assert isinstance(response, StreamingResponse)
    chunk = await anext(response.body_iterator)
    assert "event: ready" in chunk
    assert '"version": "1.0.0"' in chunk
    await response.body_iterator.aclose()


@pytest.mark.asyncio
async def test_sse_broadcasts_server_shutdown_event():
    queue: asyncio.Queue[str] = asyncio.Queue()
    _container(subscribers=[queue])
    await broadcast_sse("server_shutdown", {"reason": "graceful_shutdown"})
    assert await queue.get() == 'event: server_shutdown\ndata: {"reason": "graceful_shutdown"}\n\n'


@pytest.mark.asyncio
async def test_sse_capacity_exceeded_returns_503_with_retry_after():
    _container(max_connections=1, subscribers=[asyncio.Queue()])
    response = await events(FakeRequest())
    assert isinstance(response, JSONResponse)
    assert response.status_code == 503
    assert response.headers["retry-after"] == "30"
    assert b"sse_capacity_exceeded" in response.body