"""AI 客户端策略引擎。"""

from __future__ import annotations

from dataclasses import dataclass

from src.domain.schemas.ai_gateway import CapabilityExposure, ClientAccessPolicy


@dataclass(slots=True)
class PolicyDecision:
    """策略评估结果。"""

    allowed: bool
    policy_id: str | None
    error_code: str | None = None
    reason: str | None = None


class PolicyEngine:
    """评估客户端能力组和副作用权限。"""

    def __init__(self, policies: list[ClientAccessPolicy] | None = None) -> None:
        self._policies = [policy for policy in (policies or []) if policy.enabled]

    def evaluate(self, *, client_id: str, client_type: str, capability: CapabilityExposure) -> PolicyDecision:
        policy = self._select_policy(client_id=client_id, client_type=client_type)
        if policy is None:
            return PolicyDecision(allowed=True, policy_id=None)
        if client_id in policy.denylist:
            return self._deny(policy, "client_denied")
        if policy.allowlist and client_id not in policy.allowlist:
            return self._deny(policy, "client_not_allowed")
        if capability.capability_name in policy.denied_capabilities or "*" in policy.denied_capabilities:
            return self._deny(policy, "capability_denied")
        if policy.allowed_capability_groups and capability.capability_group not in policy.allowed_capability_groups:
            return self._deny(policy, "capability_group_denied")
        if capability.side_effects:
            if policy.side_effect_policy == "deny":
                return self._deny(policy, "side_effect_denied")
            requires_explicit_permission = policy.side_effect_policy == "require_explicit_permission"
            if requires_explicit_permission and capability.capability_name not in policy.allowlist:
                return self._deny(policy, "side_effect_requires_permission")
        return PolicyDecision(allowed=True, policy_id=policy.policy_id)

    def policy_for(self, *, client_id: str, client_type: str) -> ClientAccessPolicy | None:
        return self._select_policy(client_id=client_id, client_type=client_type)

    def _select_policy(self, *, client_id: str, client_type: str) -> ClientAccessPolicy | None:
        for policy in self._policies:
            if client_id in policy.applies_to_client_ids:
                return policy
        for policy in self._policies:
            if client_type in policy.applies_to_client_types:
                return policy
        return self._policies[0] if self._policies else None

    @staticmethod
    def _deny(policy: ClientAccessPolicy, reason: str) -> PolicyDecision:
        return PolicyDecision(allowed=False, policy_id=policy.policy_id, error_code="permission_denied", reason=reason)
