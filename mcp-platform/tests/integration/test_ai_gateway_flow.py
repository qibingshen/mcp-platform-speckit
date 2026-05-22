"""通用 AI MCP 网关集成流程测试。"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.core.config import load_ai_gateway_config
from src.domain.schemas.ai_gateway import AIGatewayConfig, AIGatewayRuntimeSettings, ClientAccessPolicy
from src.router import mcp_router
from src.services.ai_gateway.gateway import AIGateway
from src.storage.ai_client_repository import AIClientRepository
from src.storage.database import create_all, init_engine


def _client() -> TestClient:
	app = FastAPI()
	app.include_router(mcp_router.router)
	return TestClient(app)


def test_ai_gateway_representative_business_calls(monkeypatch, ai_client_headers: dict[str, str]) -> None:
	calls: list[str] = []

	async def fake_dispatch(name: str, _args: dict):
		calls.append(name)
		return {"ok": True, "name": name}

	monkeypatch.setattr(mcp_router, "_dispatch", fake_dispatch)
	client = _client()

	for tool_name in ["document.create", "report.generate", "robot.send", "test.get_task"]:
		response = client.post(
			"/mcp/tools/call",
			headers=ai_client_headers,
			json={"name": tool_name, "arguments": {"task_id": "x"}},
		)
		assert response.status_code == 200
		assert response.json()["client"]["clientType"] == "ide_assistant"

	assert calls == ["document.create", "report.generate", "robot.send", "test.get_task"]


def test_legacy_mcp_tool_call_response_remains_compatible(monkeypatch) -> None:
	async def fake_dispatch(_name: str, _args: dict):
		return {"ok": True}

	monkeypatch.setattr(mcp_router, "_dispatch", fake_dispatch)
	response = _client().post("/mcp/tools/call", json={"name": "test.get_task", "arguments": {}})

	assert response.status_code == 200
	assert response.json() == {"name": "test.get_task", "result": {"ok": True}}


def test_protocol_variants_produce_identical_business_result(monkeypatch) -> None:
	seen_args: list[dict] = []

	async def fake_dispatch(_name: str, args: dict):
		seen_args.append(args)
		return {"task_id": args["task_id"], "status": "ok"}

	monkeypatch.setattr(mcp_router, "_dispatch", fake_dispatch)
	client = _client()
	variants = [
		(
			{"X-AI-Client-ID": "generic_mcp_ide", "X-AI-Client-Type": "ide_assistant", "X-MCP-Version": "1.0.0"},
			{"name": "test.get_task", "arguments": {"task_id": "same"}},
		),
		(
			{"X-AI-Client-ID": "local_cli_agent", "X-AI-Client-Type": "local_cli", "Authorization": "Bearer token"},
			{"tool": "test.get_task", "params": {"taskId": "same"}},
		),
		(
			{"X-AI-Client-ID": "desktop_agent", "X-AI-Client-Type": "desktop_app", "X-Client-Signature": "sig"},
			{"params": {"name": "test.get_task", "arguments": {"taskId": "same"}}},
		),
	]

	results = [
		client.post("/mcp/tools/call", headers=headers, json=payload).json()["result"]
		for headers, payload in variants
	]

	assert results == [{"task_id": "same", "status": "ok"}] * 3
	assert seen_args == [{"task_id": "same"}] * 3


@pytest.mark.asyncio
async def test_gateway_records_rejected_rate_limited_failed_and_succeeded_calls(monkeypatch) -> None:
	init_engine("sqlite+aiosqlite:///:memory:")
	await create_all()
	config = AIGatewayConfig(
		ai_gateway=AIGatewayRuntimeSettings(enabled=True),
		access_policies=[
			ClientAccessPolicy(
				policy_id="test_policy",
				policy_name="测试策略",
				applies_to_client_types=["ide_assistant"],
				allowed_capability_groups=["test", "document"],
				denied_capabilities=["robot.broadcast"],
				side_effect_policy="allow",
				rate_limits={"default": {"window_seconds": 60, "max_calls": 1}},
			)
		],
	)
	monkeypatch.setattr(mcp_router, "_DEFAULT_AI_GATEWAY", AIGateway(mcp_router.TOOLS, config))

	async def fake_dispatch(name: str, _args: dict):
		if name == "document.create":
			raise RuntimeError("write failed")
		return {"ok": True}

	monkeypatch.setattr(mcp_router, "_dispatch", fake_dispatch)
	client = _client()
	headers = {"X-AI-Client-ID": "generic_mcp_ide", "X-AI-Client-Type": "ide_assistant"}

	assert client.post(
		"/mcp/tools/call",
		headers=headers,
		json={"name": "test.get_task", "arguments": {}},
	).status_code == 200
	assert client.post(
		"/mcp/tools/call",
		headers=headers,
		json={"name": "test.get_task", "arguments": {}},
	).status_code == 429
	assert client.post(
		"/mcp/tools/call",
		headers=headers,
		json={"name": "robot.broadcast", "arguments": {}},
	).status_code == 403
	assert client.post(
		"/mcp/tools/call",
		headers=headers,
		json={"name": "document.create", "arguments": {}},
	).status_code == 500

	statuses = [row.request_status for row in await AIClientRepository().query_invocations(limit=10)]
	assert set(statuses) >= {"succeeded", "rate_limited", "rejected", "failed"}


def test_new_same_category_ai_tool_profile_can_be_loaded_from_yaml(tmp_path) -> None:
		config_path = tmp_path / "ai-clients.yaml"
		config_path.write_text(
				"ai_gateway:\n"
				"  enabled: true\n"
				"client_profiles:\n"
				"  - client_id: new_ide_tool\n"
				"    display_name: 新 IDE 工具\n"
				"    client_type: ide_assistant\n"
				"    tool_family: generic_mcp\n"
				"    vendor: new\n"
				"    enabled: true\n"
				"    connection_modes: [http]\n"
				"    protocol_versions: [\"1.0.0\"]\n"
				"    default_policy_id: ide_standard\n"
				"    adapter_rule_id: mcp_standard_json\n"
				"adapter_rules:\n"
				"  - rule_id: mcp_standard_json\n"
				"    rule_name: 标准 MCP JSON\n"
				"    match_conditions:\n"
				"      client_type: ide_assistant\n"
				"    handshake_mode: mcp_initialize\n"
				"    request_decoders:\n"
				"      name_paths: [$.name]\n"
				"      arguments_paths: [$.arguments]\n"
				"    version_policy_id: mcp_v1_compat\n"
				"access_policies: []\n"
				"version_policies:\n"
				"  - version_policy_id: mcp_v1_compat\n"
				"    supported_versions: [\"1.0.0\"]\n",
				encoding="utf-8",
		)

		config = load_ai_gateway_config(config_path)
		gateway = AIGateway(mcp_router.TOOLS, config)
		decoded = gateway.decode_tool_call(
				headers={"X-AI-Client-Type": "ide_assistant"},
				payload={"name": "test.get_task", "arguments": {"task_id": "new"}},
		)

		assert config.client_profiles[0].client_id == "new_ide_tool"
		assert decoded.name == "test.get_task"
