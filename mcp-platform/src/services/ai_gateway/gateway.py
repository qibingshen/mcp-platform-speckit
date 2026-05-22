"""通用 MCP 适配网关编排。"""

from __future__ import annotations

from typing import Any

from fastapi.encoders import jsonable_encoder

from src.core.tracing import get_trace_id
from src.domain.schemas.ai_gateway import AIGatewayConfig, CapabilityExposure
from src.services.ai_gateway.capability_catalog import build_capability_catalog
from src.services.ai_gateway.client_identifier import AIClientContext
from src.services.ai_gateway.connection_manager import ConnectionManager
from src.services.ai_gateway.policy_engine import PolicyDecision, PolicyEngine
from src.services.ai_gateway.protocol_adapter import DecodedToolCall, ProtocolAdapter
from src.services.ai_gateway.rate_limiter import AsyncRateLimiter
from src.services.ai_gateway.response_formatter import format_ai_response


class AIGateway:
    """包裹现有 MCP 业务分发链路的适配网关。"""

    def __init__(self, tools: list[dict[str, Any]], config: AIGatewayConfig | None = None) -> None:
        self._tools = tools
        self._adapter = ProtocolAdapter(
            adapter_rules=config.adapter_rules if config else None,
            version_policies=config.version_policies if config else None,
        )
        self._policy_engine = PolicyEngine(config.access_policies if config else None)
        self._rate_limiter = AsyncRateLimiter()
        runtime = config.ai_gateway if config else None
        self.connection_manager = ConnectionManager(
            max_global=runtime.max_concurrent_connections if runtime else 100,
            max_per_client_type=runtime.max_connections_per_client_type if runtime else 30,
            max_per_client=runtime.max_connections_per_client if runtime else 10,
            max_sse=runtime.max_connections_per_client_type if runtime else 30,
        )

    def initialize(self, context: AIClientContext) -> dict[str, Any]:
        """生成标准 MCP 初始化响应。"""
        return {
            "protocolVersion": context.protocol_version,
            "serverInfo": {"name": "mcp-platform", "version": "0.1.0"},
            "session": {
                "sessionId": f"ai-session-{context.client_id}",
                "clientId": context.client_id,
                "clientType": context.client_type,
                "connectionMode": context.connection_mode,
                "expiresInSeconds": 3600,
            },
            "capabilities": {"tools": True, "events": True, "rateLimitHints": True},
        }

    def list_tools(self, context: AIClientContext) -> list[dict[str, Any]]:
        """按 AI 客户端响应格式返回能力目录。"""
        catalog = build_capability_catalog(self._tools)
        tools = [self._tool_payload(item) for item in catalog if item.enabled]
        if context.protocol_version != "1.0.0":
            return [{key: value for key, value in tool.items() if key != "metadata"} for tool in tools]
        return tools

    def wrap_result(self, *, name: str, result: Any, context: AIClientContext) -> dict[str, Any]:
        """按 AI 客户端规范封装调用结果。"""
        return format_ai_response(
            name=name,
            result=jsonable_encoder(result),
            trace_id=get_trace_id(),
            client_id=context.client_id,
            client_type=context.client_type,
            wrapper={"shape": "current", "result_path": "$.result"},
        )

    def decode_tool_call(self, *, headers: dict[str, str], payload: dict[str, Any]) -> DecodedToolCall:
        """将外部协议载荷转换为内部工具调用。"""
        return self._adapter.decode(headers=headers, payload=payload)

    async def evaluate_call(self, *, context: AIClientContext, capability_name: str) -> PolicyDecision:
        """执行权限和限流评估。"""
        capability = self._capability(capability_name)
        decision = self._policy_engine.evaluate(
            client_id=context.client_id,
            client_type=context.client_type,
            capability=capability,
        )
        if not decision.allowed:
            return decision
        policy = self._policy_engine.policy_for(client_id=context.client_id, client_type=context.client_type)
        limits = policy.rate_limits.get("default") if policy else None
        if limits:
            allowed = await self._rate_limiter.allow(
                scope="client",
                key=f"{context.client_id}:{capability_name}",
                window_seconds=int(limits.get("window_seconds", 60)),
                max_calls=int(limits.get("max_calls", 60)),
            )
            if not allowed:
                return PolicyDecision(
                    allowed=False,
                    policy_id=policy.policy_id,
                    error_code="rate_limited",
                    reason="rate_limit_exceeded",
                )
        return decision

    def capability_group(self, capability_name: str) -> str:
        return self._capability(capability_name).capability_group

    def _capability(self, capability_name: str) -> CapabilityExposure:
        catalog = {item.capability_name: item for item in build_capability_catalog(self._tools)}
        return catalog.get(
            capability_name,
            CapabilityExposure(
                capability_name=capability_name,
                capability_group="other",
                description=capability_name,
                input_schema={"type": "object"},
            ),
        )

    @staticmethod
    def _tool_payload(item: CapabilityExposure) -> dict[str, Any]:
        return {
            "name": item.capability_name,
            "description": item.description,
            "inputSchema": item.input_schema,
            "metadata": {
                "capabilityGroup": item.capability_group,
                "riskLevel": item.risk_level,
                "sideEffects": item.side_effects,
                "permissionRequired": f"{item.capability_group}.use",
            },
        }
