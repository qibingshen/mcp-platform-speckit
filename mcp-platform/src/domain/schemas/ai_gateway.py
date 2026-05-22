"""通用 AI 客户端适配网关数据契约。"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ClientType = Literal["ide_assistant", "local_cli", "desktop_app", "web_agent", "automation_agent", "unknown"]
ConnectionMode = Literal["http", "sse", "stdio_bridge", "web", "ide"]
HandshakeMode = Literal["mcp_initialize", "token_header", "signed_header", "anonymous_limited"]
SideEffectPolicy = Literal["deny", "allow", "require_explicit_permission"]
SessionStatus = Literal["active", "expired", "rejected", "closed"]
InvocationStatus = Literal["accepted", "rejected", "rate_limited", "failed", "succeeded"]
RiskLevel = Literal["low", "medium", "high", "critical"]


class AIClientProfile(BaseModel):
	"""外部 AI 客户端或工具类别档案。"""

	model_config = ConfigDict(extra="forbid")

	client_id: str = Field(min_length=1)
	display_name: str = Field(min_length=1)
	client_type: ClientType
	tool_family: str = Field(min_length=1)
	vendor: str | None = None
	enabled: bool = True
	connection_modes: list[ConnectionMode] = Field(min_length=1)
	protocol_versions: list[str] = Field(min_length=1)
	default_policy_id: str = Field(min_length=1)
	adapter_rule_id: str = Field(min_length=1)

	@model_validator(mode="after")
	def _unknown_uses_minimal_policy(self) -> AIClientProfile:
		if self.client_type == "unknown" and "minimal" not in self.default_policy_id:
			raise ValueError("未知客户端必须绑定最小权限策略")
		return self


class ProtocolAdapterRule(BaseModel):
	"""协议层差异化适配规则。"""

	model_config = ConfigDict(extra="forbid")

	rule_id: str = Field(min_length=1)
	rule_name: str = Field(min_length=1)
	match_conditions: dict[str, Any]
	handshake_mode: HandshakeMode
	auth_extractors: dict[str, Any] = Field(default_factory=dict)
	request_decoders: dict[str, Any] = Field(default_factory=dict)
	parameter_mappings: dict[str, Any] = Field(default_factory=dict)
	response_wrappers: dict[str, Any] = Field(default_factory=dict)
	error_mappings: dict[str, str] = Field(default_factory=dict)
	version_policy_id: str = Field(min_length=1)
	enabled: bool = True


class ClientAccessPolicy(BaseModel):
	"""AI 客户端能力访问策略。"""

	model_config = ConfigDict(extra="forbid")

	policy_id: str = Field(min_length=1)
	policy_name: str = Field(min_length=1)
	applies_to_client_types: list[ClientType] = Field(default_factory=list)
	applies_to_client_ids: list[str] = Field(default_factory=list)
	allowlist: list[str] = Field(default_factory=list)
	denylist: list[str] = Field(default_factory=list)
	allowed_capability_groups: list[str] = Field(default_factory=list)
	denied_capabilities: list[str] = Field(default_factory=list)
	side_effect_policy: SideEffectPolicy = "require_explicit_permission"
	rate_limits: dict[str, Any] = Field(default_factory=dict)
	enabled: bool = True


class CapabilityExposure(BaseModel):
	"""对 AI 客户端开放的业务能力描述。"""

	model_config = ConfigDict(extra="forbid")

	capability_name: str = Field(min_length=1)
	capability_group: str = Field(min_length=1)
	description: str = Field(min_length=1)
	input_schema: dict[str, Any]
	output_schema: dict[str, Any] | None = None
	risk_level: RiskLevel = "low"
	side_effects: list[str] = Field(default_factory=list)
	enabled: bool = True


class AIClientSessionSchema(BaseModel):
	"""AI 客户端连接会话。"""

	model_config = ConfigDict(extra="forbid")

	session_id: str = Field(min_length=1)
	client_id: str = Field(min_length=1)
	client_type: ClientType
	connection_mode: ConnectionMode
	protocol_version: str = Field(min_length=1)
	authenticated: bool = False
	auth_subject: str | None = None
	started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
	last_seen_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
	status: SessionStatus = "active"
	reject_reason: str | None = None


class AIClientInvocationRecordSchema(BaseModel):
	"""AI 客户端调用记录。"""

	model_config = ConfigDict(extra="forbid")
	invocation_id: str = Field(min_length=1)
	trace_id: str = Field(min_length=1)
	session_id: str | None = None
	client_id: str = Field(min_length=1)
	client_type: ClientType
	tool_family: str = Field(min_length=1)
	connection_mode: ConnectionMode
	protocol_version: str = Field(min_length=1)
	capability_name: str = Field(min_length=1)
	capability_group: str = Field(min_length=1)
	request_status: InvocationStatus
	started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
	finished_at: datetime | None = None
	duration_ms: int | None = Field(default=None, ge=0)
	error_code: str | None = None
	error_message: str | None = None
	request_summary: dict[str, Any] | None = None
	response_summary: dict[str, Any] | None = None


class ClientUsageAggregateSchema(BaseModel):
	"""客户端调用聚合统计。"""

	model_config = ConfigDict(extra="forbid")
	aggregate_id: str = Field(min_length=1)
	time_bucket: datetime
	client_type: ClientType
	client_id: str | None = None
	capability_group: str | None = None
	capability_name: str | None = None
	total_count: int = Field(ge=0)
	success_count: int = Field(ge=0)
	failure_count: int = Field(ge=0)
	rate_limited_count: int = Field(ge=0)
	p95_duration_ms: int | None = Field(default=None, ge=0)


class AIGatewayRuntimeSettings(BaseModel):
	"""AI 网关运行时设置。"""

	model_config = ConfigDict(extra="forbid")
	enabled: bool = False
	default_policy_id: str = "unknown_minimal"
	default_protocol_version: str = "1.0.0"
	minimum_protocol_version: str = "1.0.0"
	session_idle_timeout_seconds: int = Field(default=3600, ge=1)
	max_concurrent_connections: int = Field(default=100, ge=1)
	max_connections_per_client_type: int = Field(default=30, ge=1)
	max_connections_per_client: int = Field(default=10, ge=1)


class VersionPolicy(BaseModel):
	"""协议版本兼容策略。"""

	model_config = ConfigDict(extra="forbid")
	version_policy_id: str
	supported_versions: list[str] = Field(default_factory=list)
	deprecated_versions: list[str] = Field(default_factory=list)
	default_response_version: str = "1.0.0"
	unknown_field_policy: Literal["ignore", "reject"] = "ignore"
	unsupported_version_action: Literal["reject_with_error", "downgrade"] = "reject_with_error"


class AIGatewayAuditConfig(BaseModel):
	"""AI 网关审计配置。"""

	model_config = ConfigDict(extra="forbid")
	enabled: bool = True
	classify_by_client_type: bool = True
	record_request_summary: bool = True
	record_response_summary: bool = True
	redact_fields: list[str] = Field(default_factory=list)


class AIGatewayConfig(BaseModel):
	"""AI 网关完整配置。"""

	model_config = ConfigDict(extra="forbid")
	ai_gateway: AIGatewayRuntimeSettings = Field(default_factory=AIGatewayRuntimeSettings)
	client_profiles: list[AIClientProfile] = Field(default_factory=list)
	adapter_rules: list[ProtocolAdapterRule] = Field(default_factory=list)
	access_policies: list[ClientAccessPolicy] = Field(default_factory=list)
	version_policies: list[VersionPolicy] = Field(default_factory=list)
	audit: AIGatewayAuditConfig = Field(default_factory=AIGatewayAuditConfig)
