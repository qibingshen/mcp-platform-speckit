"""AI 客户端可见能力目录。"""

from __future__ import annotations

from typing import Any

from src.domain.schemas.ai_gateway import CapabilityExposure


def _group_for_tool(name: str) -> str:
    if name.startswith("document."):
        return "document"
    if name.startswith("report."):
        return "report"
    if name.startswith("robot."):
        return "robot"
    if name == "test.deliver_report":
        return "delivery"
    if name.startswith("test."):
        return "test"
    if name.startswith("swagger."):
        return "swagger"
    if name.startswith("cli."):
        return "cli"
    return "other"


def _risk_for_group(group: str, name: str) -> str:
    if group in {"robot", "delivery"} or name in {"document.create", "document.edit", "test.run"}:
        return "high"
    if group in {"document", "test", "report"}:
        return "medium"
    return "low"


def _side_effects(group: str, name: str) -> list[str]:
    effects: list[str] = []
    if name.startswith("document.") and name not in {"document.export_task_status", "document.export"}:
        effects.append("online_document_write")
    if name.startswith("robot."):
        effects.append("robot_message_send")
    if name == "test.run":
        effects.append("test_execution")
    if name == "test.deliver_report":
        effects.append("report_delivery")
    return effects


def build_capability_catalog(tools: list[dict[str, Any]]) -> list[CapabilityExposure]:
    """从现有 MCP Tool 定义生成 AI 客户端能力目录。"""
    catalog: list[CapabilityExposure] = []
    for tool in tools:
        name = tool["name"]
        group = _group_for_tool(name)
        catalog.append(
            CapabilityExposure(
                capability_name=name,
                capability_group=group,
                description=tool.get("description", name),
                input_schema=tool.get("input_schema") or tool.get("inputSchema") or {"type": "object"},
                risk_level=_risk_for_group(group, name),
                side_effects=_side_effects(group, name),
                enabled=True,
            )
        )
    return catalog
