from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.docs.app import create_docs_app


def test_swagger_docs_app_exposes_ui_and_openapi() -> None:
    app = create_docs_app()
    client = TestClient(app)

    swagger = client.get("/swagger")
    docs = client.get("/docs")
    openapi = client.get("/openapi.json")

    assert swagger.status_code == 200
    assert docs.status_code == 200
    assert "Swagger UI" in swagger.text
    assert openapi.status_code == 200
    assert "/mcp/tools/document.create" in openapi.json()["paths"]


def test_swagger_docs_app_disabled_mode_returns_404() -> None:
    app = create_docs_app(enabled=False)
    client = TestClient(app)

    assert client.get("/swagger").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def test_swagger_try_it_out_proxies_to_core_mcp() -> None:
    core = FastAPI()

    @core.post("/mcp/tools/call")
    async def call_tool(payload: dict):
        return {"name": payload["name"], "result": {"ok": True, "arguments": payload["arguments"]}}

    app = create_docs_app(core_app=core)
    client = TestClient(app)

    response = client.post(
        "/swagger/try-it-out",
        json={"name": "robot.query_history", "arguments": {"platform": "dingtalk", "corp_id": "corpDemo"}},
        headers={"Authorization": "Bearer test", "X-MCP-Version": "1.0.0"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "robot.query_history"
    assert response.json()["result"]["ok"] is True


def test_swagger_try_it_out_can_be_disabled() -> None:
    app = create_docs_app(try_it_out_enabled=False)
    client = TestClient(app)

    response = client.post("/swagger/try-it-out", json={"name": "robot.query_history", "arguments": {}})

    assert response.status_code == 404


def test_swagger_try_it_out_requires_tool_name() -> None:
    app = create_docs_app()
    client = TestClient(app)

    response = client.post("/swagger/try-it-out", json={"arguments": {}})

    assert response.status_code == 400
    assert response.json()["error"] == "missing_required_field"
    assert response.json()["field"] == "name"