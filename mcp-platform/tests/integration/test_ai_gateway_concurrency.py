"""AI 网关混合并发与连接治理测试。"""

from __future__ import annotations

import asyncio

import httpx
import pytest
from fastapi import FastAPI

from src.domain.schemas.ai_gateway import AIGatewayConfig, AIGatewayRuntimeSettings
from src.router import mcp_router
from src.services.ai_gateway.gateway import AIGateway


def _app() -> FastAPI:
    app = FastAPI()
    app.include_router(mcp_router.router)
    return app


@pytest.mark.asyncio
async def test_mixed_client_concurrent_calls_are_isolated(monkeypatch) -> None:
    async def fake_dispatch(_name: str, args: dict):
        await asyncio.sleep(0.01)
        return {"task_id": args["task_id"], "ok": True}

    monkeypatch.setattr(mcp_router, "_dispatch", fake_dispatch)
    transport = httpx.ASGITransport(app=_app())
    variants = [
        (
            {"X-AI-Client-ID": "ide", "X-AI-Client-Type": "ide_assistant"},
            {"name": "test.get_task", "arguments": {"task_id": "ide"}},
        ),
        (
            {"X-AI-Client-ID": "cli", "X-AI-Client-Type": "local_cli"},
            {"tool": "test.get_task", "params": {"taskId": "cli"}},
        ),
        (
            {"X-AI-Client-ID": "web", "X-AI-Client-Type": "web_agent"},
            {"tool": "test.get_task", "input": {"taskId": "web"}},
        ),
        (
            {"X-AI-Client-ID": "desk", "X-AI-Client-Type": "desktop_app"},
            {"params": {"name": "test.get_task", "arguments": {"taskId": "desk"}}},
        ),
        (
            {"X-AI-Client-ID": "auto", "X-AI-Client-Type": "automation_agent"},
            {"task": {"tool": "test.get_task", "input": {"taskId": "auto"}}},
        ),
    ]

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        responses = await asyncio.gather(
            *[client.post("/mcp/tools/call", headers=headers, json=payload) for headers, payload in variants]
        )

    assert [response.status_code for response in responses] == [200, 200, 200, 200, 200]
    assert sorted(response.json()["result"]["task_id"] for response in responses) == [
        "auto",
        "cli",
        "desk",
        "ide",
        "web",
    ]


@pytest.mark.asyncio
async def test_sse_connection_governance_rejects_when_limit_exceeded(monkeypatch) -> None:
    config = AIGatewayConfig(
        ai_gateway=AIGatewayRuntimeSettings(
            enabled=True,
            max_concurrent_connections=1,
            max_connections_per_client_type=1,
            max_connections_per_client=1,
        )
    )
    gateway = AIGateway(mcp_router.TOOLS, config)
    context = mcp_router.identify_client(
        type(
            "RequestStub",
            (),
            {"headers": {"X-AI-Client-ID": "existing", "X-AI-Client-Type": "ide_assistant"}},
        )()
    )
    context.connection_mode = "sse"
    await gateway.connection_manager.acquire(context)
    monkeypatch.setattr(mcp_router, "_DEFAULT_AI_GATEWAY", gateway)
    transport = httpx.ASGITransport(app=_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://test", timeout=1.0) as client:
        response = await client.get(
            "/mcp/events",
            headers={"X-AI-Client-ID": "ide", "X-AI-Client-Type": "ide_assistant"},
        )

    assert response.status_code == 429
    assert response.json()["error"]["code"] == "connection_limit_exceeded"
