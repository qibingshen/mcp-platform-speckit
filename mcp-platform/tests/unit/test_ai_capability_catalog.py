"""AI 网关能力目录测试。"""

from __future__ import annotations

from src.router.mcp_router import TOOLS
from src.services.ai_gateway.capability_catalog import build_capability_catalog


def test_capability_catalog_groups_existing_mcp_tools() -> None:
    catalog = build_capability_catalog(TOOLS)
    groups = {item.capability_group for item in catalog}

    assert {"document", "report", "robot", "test", "delivery"}.issubset(groups)
    assert all(item.capability_name for item in catalog)
    assert all(item.input_schema["type"] == "object" for item in catalog)
