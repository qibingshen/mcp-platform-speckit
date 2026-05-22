"""AI 客户端权限与限流单元测试。"""

from __future__ import annotations

import pytest

from src.domain.schemas.ai_gateway import CapabilityExposure, ClientAccessPolicy
from src.services.ai_gateway.policy_engine import PolicyEngine
from src.services.ai_gateway.rate_limiter import AsyncRateLimiter


def _capability(name: str, group: str, side_effects: list[str] | None = None) -> CapabilityExposure:
	return CapabilityExposure(
		capability_name=name,
		capability_group=group,
		description=name,
		input_schema={"type": "object"},
		side_effects=side_effects or [],
	)


def test_policy_engine_allowlist_denylist_and_capability_overrides() -> None:
	policy = ClientAccessPolicy(
		policy_id="ide_standard",
		policy_name="IDE 标准",
		applies_to_client_types=["ide_assistant"],
		allowlist=["client-ok"],
		denylist=["client-bad"],
		allowed_capability_groups=["document", "test"],
		denied_capabilities=["test.run"],
		side_effect_policy="allow",
	)
	engine = PolicyEngine([policy])

	assert engine.evaluate(
		client_id="client-ok",
		client_type="ide_assistant",
		capability=_capability("document.create", "document"),
	).allowed
	assert not engine.evaluate(
		client_id="client-bad",
		client_type="ide_assistant",
		capability=_capability("document.create", "document"),
	).allowed
	denied = engine.evaluate(
		client_id="client-ok",
		client_type="ide_assistant",
		capability=_capability("test.run", "test"),
	)
	assert not denied.allowed
	assert denied.error_code == "permission_denied"


def test_side_effect_protection_requires_explicit_permission() -> None:
	policy = ClientAccessPolicy(
		policy_id="safe",
		policy_name="安全策略",
		applies_to_client_types=["ide_assistant"],
		allowed_capability_groups=["document", "robot", "test", "delivery"],
		side_effect_policy="require_explicit_permission",
	)
	engine = PolicyEngine([policy])

	for name, group in [
		("robot.send", "robot"),
		("robot.broadcast", "robot"),
		("document.create", "document"),
		("test.run", "test"),
		("test.deliver_report", "delivery"),
	]:
		result = engine.evaluate(
			client_id="client-ok",
			client_type="ide_assistant",
			capability=_capability(name, group, ["side_effect"]),
		)
		assert not result.allowed
		assert result.error_code == "permission_denied"


@pytest.mark.asyncio
async def test_rate_limiter_by_client_type_client_and_capability() -> None:
	limiter = AsyncRateLimiter()

	assert await limiter.allow(scope="client", key="client-a", window_seconds=60, max_calls=1)
	assert not await limiter.allow(scope="client", key="client-a", window_seconds=60, max_calls=1)
	assert await limiter.allow(scope="client_type", key="ide_assistant", window_seconds=60, max_calls=1)
	assert not await limiter.allow(scope="client_type", key="ide_assistant", window_seconds=60, max_calls=1)
	assert await limiter.allow(scope="capability", key="test.run", window_seconds=60, max_calls=1)
	assert not await limiter.allow(scope="capability", key="test.run", window_seconds=60, max_calls=1)
