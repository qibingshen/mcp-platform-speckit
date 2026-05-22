"""文档写入 MCP 路由性能基准。"""
from __future__ import annotations

import asyncio
import math
import time
from types import SimpleNamespace

import httpx
import pytest
from fastapi import FastAPI

from src.container import set_container
from src.core.config import AppConfig, DingTalkConfig
from src.core.errors import install_error_handlers
from src.domain.ports import DocumentInfo
from src.router.mcp_router import router


class FastDocumentService:
    async def create(self, req):
        return DocumentInfo(doc_id="doc", title=req.title, url="https://doc", dir_path=req.dir_path or "/")


def _app() -> FastAPI:
    config = AppConfig(dingtalk=[DingTalkConfig(corp_id="corp", app_key="k", app_secret="s")])
    set_container(SimpleNamespace(config=config, documents=FastDocumentService(), sse_subscribers=[]))
    app = FastAPI()
    install_error_handlers(app)
    app.include_router(router)
    return app


def _p95_ms(values: list[float]) -> float:
    return sorted(values)[math.ceil(len(values) * 0.95) - 1]


@pytest.mark.asyncio
async def test_doc_create_p95_response_time_under_5s():
    transport = httpx.ASGITransport(app=_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        async def call_once(index: int) -> float:
            started = time.perf_counter()
            response = await client.post(
                "/mcp/tools/call",
                json={
                    "name": "document.create",
                    "arguments": {"platform": "dingtalk", "corp_id": "corp", "title": f"doc-{index}"},
                },
            )
            elapsed_ms = (time.perf_counter() - started) * 1000
            assert response.status_code == 200
            return elapsed_ms

        durations = await asyncio.gather(*(call_once(i) for i in range(10)))
    measured_p95 = _p95_ms(durations)
    assert measured_p95 <= 5000, f"doc_create P95={measured_p95:.2f}ms > 5000ms"