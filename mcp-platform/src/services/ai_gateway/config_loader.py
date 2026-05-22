"""AI 客户端配置校验辅助。"""

from __future__ import annotations

from src.domain.schemas.ai_gateway import AIGatewayConfig


def validate_same_category_onboarding(config: AIGatewayConfig, *, client_id: str) -> list[str]:
    """校验新增同类 AI 工具只需增加配置即可接入。"""
    errors: list[str] = []
    profile = next((item for item in config.client_profiles if item.client_id == client_id), None)
    if profile is None:
        return [f"client profile not found: {client_id}"]
    if not any(rule.rule_id == profile.adapter_rule_id and rule.enabled for rule in config.adapter_rules):
        errors.append(f"adapter rule not found or disabled: {profile.adapter_rule_id}")
    if not any(policy.policy_id == profile.default_policy_id and policy.enabled for policy in config.access_policies):
        errors.append(f"access policy not found or disabled: {profile.default_policy_id}")
    if not profile.protocol_versions:
        errors.append("protocol_versions must not be empty")
    if not profile.connection_modes:
        errors.append("connection_modes must not be empty")
    return errors
