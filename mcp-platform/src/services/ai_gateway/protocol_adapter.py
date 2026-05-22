"""AI 客户端协议适配规则执行器。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.domain.schemas.ai_gateway import ProtocolAdapterRule, VersionPolicy
from src.services.ai_gateway.errors import AIGatewayError


@dataclass(slots=True)
class DecodedToolCall:
    """协议适配后的内部工具调用。"""

    name: str
    arguments: dict[str, Any]
    auth: dict[str, Any]
    metadata: dict[str, Any]
    rule_id: str


DEFAULT_VERSION_POLICY = VersionPolicy(version_policy_id="mcp_v1_compat", supported_versions=["1.0.0"])
DEFAULT_PARAMETER_ALIASES = {"taskId": "task_id", "dryRun": "dry_run", "corpId": "corp_id", "docId": "doc_id"}


class ProtocolAdapter:
    """根据客户端类型和载荷形态抹平协议差异。"""

    def __init__(
        self,
        adapter_rules: list[ProtocolAdapterRule] | None = None,
        version_policies: list[VersionPolicy] | None = None,
    ) -> None:
        self.adapter_rules = adapter_rules or self._default_rules()
        self.version_policies = {
            policy.version_policy_id: policy for policy in (version_policies or [DEFAULT_VERSION_POLICY])
        }

    @classmethod
    def default(cls) -> ProtocolAdapter:
        return cls()

    def match_rule(self, *, headers: dict[str, str], payload: dict[str, Any]) -> ProtocolAdapterRule:
        client_type = self._header(headers, "X-AI-Client-Type") or payload.get("clientType") or "unknown"
        for rule in self.adapter_rules:
            if not rule.enabled:
                continue
            expected = rule.match_conditions.get("client_type")
            if expected == client_type:
                return rule
        for rule in self.adapter_rules:
            if rule.enabled and rule.match_conditions.get("client_type") == "unknown":
                return rule
        raise AIGatewayError(
            code="adapter_rule_not_found",
            message="未找到匹配的 AI 客户端协议适配规则",
            http_status=400,
            details={"client_type": client_type},
        )

    def decode(self, *, headers: dict[str, str], payload: dict[str, Any]) -> DecodedToolCall:
        rule = self.match_rule(headers=headers, payload=payload)
        protocol_version = self._header(headers, "X-MCP-Version") or payload.get("protocolVersion") or "1.0.0"
        self.evaluate_version(protocol_version, rule)
        name = self._extract_first(payload, rule.request_decoders.get("name_paths", ["$.name", "$.tool"]))
        argument_paths = rule.request_decoders.get("arguments_paths", ["$.arguments", "$.params"])
        raw_args = self._extract_first(payload, argument_paths)
        if isinstance(raw_args, dict) and "arguments" in raw_args and isinstance(raw_args["arguments"], dict):
            raw_args = raw_args["arguments"]
        if not name and isinstance(raw_args, dict):
            name = raw_args.pop("name", None)
        if not name:
            raise AIGatewayError(code="invalid_arguments", message="缺少工具名称", http_status=400)
        if not isinstance(raw_args, dict):
            raw_args = {}
        aliases = DEFAULT_PARAMETER_ALIASES | rule.parameter_mappings.get("aliases", {})
        return DecodedToolCall(
            name=str(name),
            arguments={aliases.get(key, key): value for key, value in raw_args.items()},
            auth=self._extract_auth(headers, rule),
            metadata={
                "client_type": rule.match_conditions.get("client_type"),
                "protocol_version": self._header(headers, "X-MCP-Version"),
            },
            rule_id=rule.rule_id,
        )

    def evaluate_version(self, protocol_version: str, rule: ProtocolAdapterRule) -> None:
        policy = self.version_policies.get(rule.version_policy_id, DEFAULT_VERSION_POLICY)
        if (
            policy.supported_versions
            and protocol_version not in policy.supported_versions
            and policy.unsupported_version_action == "reject_with_error"
        ):
            raise AIGatewayError(
                code="protocol_version_unsupported",
                message="不支持的 MCP 协议版本",
                http_status=400,
                details={"protocol_version": protocol_version, "supported_versions": policy.supported_versions},
            )

    @staticmethod
    def _extract_first(payload: dict[str, Any], paths: list[str]) -> Any:
        for path in paths:
            value = ProtocolAdapter._extract_path(payload, path)
            if value is not None:
                return value
        return None

    @staticmethod
    def _extract_path(payload: dict[str, Any], path: str) -> Any:
        if not path.startswith("$."):
            return None
        current: Any = payload
        for part in path[2:].split("."):
            if not isinstance(current, dict) or part not in current:
                return None
            current = current[part]
        return current

    @staticmethod
    def _extract_auth(headers: dict[str, str], rule: ProtocolAdapterRule) -> dict[str, Any]:
        auth: dict[str, Any] = {}
        for name, extractor in rule.auth_extractors.items():
            if isinstance(extractor, str) and extractor.startswith("header:"):
                header_name = extractor.split(":", 1)[1]
                value = ProtocolAdapter._header(headers, header_name)
                if value is not None:
                    auth[name] = value
        return auth

    @staticmethod
    def _header(headers: dict[str, str], name: str) -> str | None:
        return headers.get(name) or headers.get(name.lower()) or headers.get(name.upper())

    @staticmethod
    def _default_rules() -> list[ProtocolAdapterRule]:
        return [
            ProtocolAdapterRule(
                rule_id="mcp_standard_json",
                rule_name="标准 MCP JSON",
                match_conditions={"client_type": "ide_assistant"},
                handshake_mode="mcp_initialize",
                auth_extractors={"client_id": "header:X-AI-Client-ID"},
                request_decoders={"name_paths": ["$.name"], "arguments_paths": ["$.arguments"]},
                parameter_mappings={"aliases": DEFAULT_PARAMETER_ALIASES},
                response_wrappers={"default": {"shape": "current", "result_path": "$.result"}},
                version_policy_id="mcp_v1_compat",
            ),
            ProtocolAdapterRule(
                rule_id="token_header_json",
                rule_name="Header Token JSON",
                match_conditions={"client_type": "local_cli"},
                handshake_mode="token_header",
                auth_extractors={"bearer_token": "header:Authorization"},
                request_decoders={
                    "name_paths": ["$.tool", "$.name"],
                    "arguments_paths": ["$.params", "$.arguments"],
                },
                parameter_mappings={"aliases": DEFAULT_PARAMETER_ALIASES},
                response_wrappers={"default": {"shape": "current", "result_path": "$.result"}},
                version_policy_id="mcp_v1_compat",
            ),
            ProtocolAdapterRule(
                rule_id="signed_header_json",
                rule_name="签名 Header JSON",
                match_conditions={"client_type": "desktop_app"},
                handshake_mode="signed_header",
                auth_extractors={"signature": "header:X-Client-Signature"},
                request_decoders={
                    "name_paths": ["$.params.name", "$.name"],
                    "arguments_paths": ["$.params.arguments", "$.arguments"],
                },
                parameter_mappings={"aliases": DEFAULT_PARAMETER_ALIASES},
                response_wrappers={"default": {"shape": "current", "result_path": "$.result"}},
                version_policy_id="mcp_v1_compat",
            ),
            ProtocolAdapterRule(
                rule_id="web_agent_json",
                rule_name="网页 Agent JSON",
                match_conditions={"client_type": "web_agent"},
                handshake_mode="token_header",
                request_decoders={
                    "name_paths": ["$.tool", "$.name"],
                    "arguments_paths": ["$.input", "$.arguments"],
                },
                parameter_mappings={"aliases": DEFAULT_PARAMETER_ALIASES},
                version_policy_id="mcp_v1_compat",
            ),
            ProtocolAdapterRule(
                rule_id="automation_agent_json",
                rule_name="自动化 Agent JSON",
                match_conditions={"client_type": "automation_agent"},
                handshake_mode="token_header",
                request_decoders={
                    "name_paths": ["$.task.tool", "$.tool", "$.name"],
                    "arguments_paths": ["$.task.input", "$.arguments"],
                },
                parameter_mappings={"aliases": DEFAULT_PARAMETER_ALIASES},
                version_policy_id="mcp_v1_compat",
            ),
            ProtocolAdapterRule(
                rule_id="unknown_limited_json",
                rule_name="通用客户端兼容 JSON",
                match_conditions={"client_type": "unknown"},
                handshake_mode="anonymous_limited",
                request_decoders={
                    "name_paths": ["$.name", "$.tool"],
                    "arguments_paths": ["$.arguments", "$.params"],
                },
                parameter_mappings={"aliases": DEFAULT_PARAMETER_ALIASES},
                version_policy_id="mcp_v1_compat",
            ),
        ]
