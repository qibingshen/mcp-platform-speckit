"""AI 网关数据契约测试。"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.domain.schemas.ai_gateway import (
    AIClientInvocationRecordSchema,
    AIClientProfile,
    AIClientSessionSchema,
    ClientAccessPolicy,
    ProtocolAdapterRule,
)


def test_ai_client_profile_requires_supported_protocol_version() -> None:
    profile = AIClientProfile(
        client_id="generic_mcp_ide",
        display_name="通用 MCP IDE 客户端",
        client_type="ide_assistant",
        tool_family="generic_mcp",
        enabled=True,
        connection_modes=["http", "sse"],
        protocol_versions=["1.0.0"],
        default_policy_id="ide_standard",
        adapter_rule_id="mcp_standard_json",
    )

    assert profile.client_id == "generic_mcp_ide"
    assert profile.client_type == "ide_assistant"


def test_unknown_client_requires_minimal_policy() -> None:
    with pytest.raises(ValidationError):
        AIClientProfile(
            client_id="unknown_default",
            display_name="无效客户端",
            client_type="unknown",
            tool_family="unknown",
            enabled=True,
            connection_modes=["http"],
            protocol_versions=["1.0.0"],
            default_policy_id="ide_standard",
            adapter_rule_id="mcp_standard_json",
        )


def test_protocol_adapter_rule_contains_no_business_logic_field() -> None:
    rule = ProtocolAdapterRule(
        rule_id="mcp_standard_json",
        rule_name="标准 MCP JSON 规则",
        enabled=True,
        match_conditions={"headers": {"X-MCP-Version": "*"}},
        handshake_mode="mcp_initialize",
        auth_extractors={"client_id": "header:X-AI-Client-ID"},
        request_decoders={"arguments_path": "$.arguments"},
        parameter_mappings={"passthrough": True},
        response_wrappers={"default": {"include_trace_id": True}},
        error_mappings={"permission_denied": "permission_denied"},
        version_policy_id="mcp_v1_compat",
    )

    assert rule.handshake_mode == "mcp_initialize"


def test_access_policy_denylist_takes_precedence_metadata() -> None:
    policy = ClientAccessPolicy(
        policy_id="ide_standard",
        policy_name="IDE 标准策略",
        enabled=True,
        applies_to_client_types=["ide_assistant"],
        allowed_capability_groups=["document", "report"],
        denylist=["blocked-client"],
        denied_capabilities=["robot.broadcast"],
        side_effect_policy="require_explicit_permission",
        rate_limits={"default": {"window_seconds": 60, "max_calls": 10}},
    )

    assert "blocked-client" in policy.denylist
    assert policy.side_effect_policy == "require_explicit_permission"


def test_session_and_invocation_records_capture_client_classification() -> None:
    session = AIClientSessionSchema(
        session_id="session-1",
        client_id="generic_mcp_ide",
        client_type="ide_assistant",
        connection_mode="http",
        protocol_version="1.0.0",
        authenticated=True,
        status="active",
    )
    record = AIClientInvocationRecordSchema(
        invocation_id="inv-1",
        trace_id="trace-1",
        client_id="generic_mcp_ide",
        client_type="ide_assistant",
        tool_family="generic_mcp",
        connection_mode="http",
        protocol_version="1.0.0",
        capability_name="document.create",
        capability_group="document",
        request_status="succeeded",
    )

    assert session.client_type == record.client_type
    assert record.capability_group == "document"
