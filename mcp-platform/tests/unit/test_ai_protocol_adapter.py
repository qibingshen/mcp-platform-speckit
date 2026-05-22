"""AI 客户端协议适配规则测试。"""

from __future__ import annotations

import pytest

from src.domain.schemas.ai_gateway import ProtocolAdapterRule, VersionPolicy
from src.services.ai_gateway.errors import AIGatewayError
from src.services.ai_gateway.protocol_adapter import ProtocolAdapter
from src.services.ai_gateway.response_formatter import format_ai_response


def _adapter() -> ProtocolAdapter:
	return ProtocolAdapter.default()


@pytest.mark.parametrize(
	("headers", "payload", "expected_type"),
	[
		({"X-AI-Client-Type": "ide_assistant", "X-MCP-Version": "1.0.0"}, {"name": "test.get_task"}, "ide_assistant"),
		({"X-AI-Client-Type": "local_cli", "Authorization": "Bearer t"}, {"tool": "test.get_task"}, "local_cli"),
		({"X-AI-Client-Type": "desktop_app", "X-Client-Signature": "sig"}, {"method": "tools/call"}, "desktop_app"),
		({"X-AI-Client-Type": "web_agent"}, {"action": "call_tool"}, "web_agent"),
		({"X-AI-Client-Type": "automation_agent"}, {"task": {"tool": "test.get_task"}}, "automation_agent"),
		({}, {"name": "test.get_task"}, "unknown"),
	],
)
def test_protocol_rule_matching_by_client_category(headers: dict[str, str], payload: dict, expected_type: str) -> None:
	rule = _adapter().match_rule(headers=headers, payload=payload)

	assert rule.match_conditions["client_type"] == expected_type


@pytest.mark.parametrize(
	("headers", "payload"),
	[
		({"X-AI-Client-Type": "ide_assistant"}, {"name": "test.get_task", "arguments": {"task_id": "1"}}),
		(
			{"X-AI-Client-Type": "local_cli", "Authorization": "Bearer t"},
			{"tool": "test.get_task", "params": {"taskId": "1"}},
		),
		(
			{"X-AI-Client-Type": "desktop_app", "X-Client-Signature": "sig"},
			{"params": {"name": "test.get_task", "arguments": {"taskId": "1"}}},
		),
		({}, {"name": "test.get_task", "arguments": {"task_id": "1"}}),
	],
)
def test_request_decoding_variants(headers: dict[str, str], payload: dict) -> None:
	decoded = _adapter().decode(headers=headers, payload=payload)

	assert decoded.name == "test.get_task"
	assert decoded.arguments == {"task_id": "1"}


def test_parameter_alias_mapping_and_nested_arguments() -> None:
	decoded = _adapter().decode(
		headers={"X-AI-Client-Type": "automation_agent"},
		payload={"task": {"tool": "test.get_task", "input": {"taskId": "abc", "dryRun": True}}},
	)

	assert decoded.arguments == {"task_id": "abc", "dry_run": True}


def test_response_wrapper_for_current_and_legacy_shapes() -> None:
	current = format_ai_response(
		name="test.get_task",
		result={"ok": True},
		trace_id="trace-1",
		client_id="generic_mcp_ide",
		client_type="ide_assistant",
		wrapper={"shape": "current"},
	)
	legacy = format_ai_response(
		name="test.get_task",
		result={"ok": True},
		trace_id="trace-1",
		client_id="generic_mcp_ide",
		client_type="ide_assistant",
		wrapper={"shape": "legacy", "result_path": "$.data"},
	)

	assert current["result"] == {"ok": True}
	assert current["traceId"] == "trace-1"
	assert legacy["data"] == {"ok": True}
	assert legacy["client"]["clientType"] == "ide_assistant"


def test_unsupported_version_raises_gateway_error() -> None:
	adapter = ProtocolAdapter(
		adapter_rules=[
			ProtocolAdapterRule(
				rule_id="strict",
				rule_name="strict",
				match_conditions={"client_type": "ide_assistant"},
				handshake_mode="mcp_initialize",
				version_policy_id="strict_v1",
			)
		],
		version_policies=[VersionPolicy(version_policy_id="strict_v1", supported_versions=["1.0.0"])],
	)

	with pytest.raises(AIGatewayError) as exc_info:
		adapter.decode(headers={"X-AI-Client-Type": "ide_assistant", "X-MCP-Version": "2.0.0"}, payload={"name": "x"})

	assert exc_info.value.code == "protocol_version_unsupported"


def test_version_compatibility_allows_current_old_downgrade_and_ignores_unknown_fields() -> None:
	adapter = ProtocolAdapter(
		adapter_rules=[
			ProtocolAdapterRule(
				rule_id="compat",
				rule_name="compat",
				match_conditions={"client_type": "ide_assistant"},
				handshake_mode="mcp_initialize",
				request_decoders={"name_paths": ["$.name"], "arguments_paths": ["$.arguments"]},
				version_policy_id="compat_v1",
			)
		],
		version_policies=[
			VersionPolicy(
				version_policy_id="compat_v1",
				supported_versions=["1.0.0"],
				deprecated_versions=["0.9.0"],
				unsupported_version_action="downgrade",
			)
		],
	)

	current = adapter.decode(
		headers={"X-AI-Client-Type": "ide_assistant", "X-MCP-Version": "1.0.0"},
		payload={"name": "test.get_task", "arguments": {"task_id": "1"}, "extra": "ignored"},
	)
	old = adapter.decode(
		headers={"X-AI-Client-Type": "ide_assistant", "X-MCP-Version": "0.9.0"},
		payload={"name": "test.get_task", "arguments": {"task_id": "1"}},
	)

	assert current.name == old.name == "test.get_task"


def test_version_compatibility_rejects_below_supported_minimum() -> None:
	adapter = ProtocolAdapter.default()

	with pytest.raises(AIGatewayError):
		adapter.decode(headers={"X-AI-Client-Type": "ide_assistant", "X-MCP-Version": "0.5.0"}, payload={"name": "x"})
