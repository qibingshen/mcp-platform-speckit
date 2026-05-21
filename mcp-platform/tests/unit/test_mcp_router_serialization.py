from __future__ import annotations

from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.router import mcp_router


def test_tool_call_serializes_datetime_result(monkeypatch) -> None:
    async def fake_dispatch(_name: str, _args: dict):
        return {"doc_id": "doc-1", "created_at": datetime(2026, 5, 20, 10, 0, tzinfo=UTC)}

    monkeypatch.setattr(mcp_router, "_dispatch", fake_dispatch)
    app = FastAPI()
    app.include_router(mcp_router.router)

    response = TestClient(app).post("/mcp/tools/call", json={"name": "document.create", "arguments": {}})

    assert response.status_code == 200
    assert response.json()["result"] == {"doc_id": "doc-1", "created_at": "2026-05-20T10:00:00+00:00"}
