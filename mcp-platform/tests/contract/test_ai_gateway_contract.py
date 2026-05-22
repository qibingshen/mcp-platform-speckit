"""通用 AI MCP 网关契约测试。"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.router import internal_router, mcp_router
from src.storage.ai_client_repository import AIClientRepository
from src.storage.database import create_all, init_engine


def _client() -> TestClient:
	app = FastAPI()
	app.include_router(mcp_router.router)
	app.include_router(internal_router.router)
	return TestClient(app)


def test_mcp_initialize_returns_session_and_server_capabilities(ai_client_headers: dict[str, str]) -> None:
	response = _client().post(
		"/mcp/initialize",
		headers=ai_client_headers,
		json={
			"protocolVersion": "1.0.0",
			"clientInfo": {"name": "generic-ai-client", "version": "1.0.0", "type": "ide_assistant"},
			"capabilities": {"tools": True},
		},
	)

	assert response.status_code == 200
	body = response.json()
	assert body["protocolVersion"] == "1.0.0"
	assert body["serverInfo"]["name"] == "mcp-platform"
	assert body["session"]["clientId"] == "generic_mcp_ide"
	assert body["session"]["clientType"] == "ide_assistant"
	assert body["capabilities"]["tools"] is True


def test_tools_list_includes_capability_metadata_for_ai_client(ai_client_headers: dict[str, str]) -> None:
	response = _client().post("/mcp/tools/list", headers=ai_client_headers)

	assert response.status_code == 200
	document_tool = next(tool for tool in response.json()["tools"] if tool["name"] == "document.create")
	assert "inputSchema" in document_tool
	assert document_tool["metadata"]["capabilityGroup"] == "document"
	assert document_tool["metadata"]["riskLevel"] in {"medium", "high"}


def test_tools_call_wraps_ai_client_response(monkeypatch, ai_client_headers: dict[str, str]) -> None:
	async def fake_dispatch(_name: str, args: dict):
		return {"task_id": args["task_id"], "status": "not_found"}

	monkeypatch.setattr(mcp_router, "_dispatch", fake_dispatch)
	response = _client().post(
		"/mcp/tools/call",
		headers=ai_client_headers,
		json={"name": "test.get_task", "arguments": {"task_id": "not-exists"}},
	)

	assert response.status_code == 200
	body = response.json()
	assert body["name"] == "test.get_task"
	assert body["result"] == {"task_id": "not-exists", "status": "not_found"}
	assert body["client"] == {"clientId": "generic_mcp_ide", "clientType": "ide_assistant"}
	assert body["traceId"]


@pytest.mark.asyncio
async def test_ai_client_internal_query_and_policy_endpoints() -> None:
	init_engine("sqlite+aiosqlite:///:memory:")
	await create_all()
	await AIClientRepository().append_invocation(
		invocation_id="inv-contract-1",
		trace_id="trace-contract-1",
		client_id="generic_mcp_ide",
		client_type="ide_assistant",
		tool_family="generic_mcp",
		connection_mode="http",
		protocol_version="1.0.0",
		capability_name="test.get_task",
		capability_group="test",
		request_status="succeeded",
		started_at=datetime.now(UTC),
	)
	client = _client()

	invocations = client.get("/internal/ai-clients/invocations", params={"client_type": "ide_assistant"})
	statistics = client.get("/internal/ai-clients/statistics", params={"bucket": "hour"})
	policy = client.post(
		"/internal/ai-clients/policies/evaluate",
		json={
			"client_id": "generic_mcp_ide",
			"client_type": "ide_assistant",
			"capability_name": "test.get_task",
			"capability_group": "test",
		},
	)

	assert invocations.status_code == 200
	assert invocations.json()["items"][0]["invocation_id"] == "inv-contract-1"
	assert statistics.status_code == 200
	assert statistics.json()["items"][0]["total_count"] == 1
	assert policy.status_code == 200
	assert policy.json()["allowed"] is True
