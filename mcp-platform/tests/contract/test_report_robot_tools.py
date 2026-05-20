"""报告与机器人 Tool Schema 契约测试。"""
from __future__ import annotations

from src.router.mcp_router import TOOLS


def _tool(name: str) -> dict:
    return next(tool for tool in TOOLS if tool["name"] == name)


def test_report_tools_schema():
    assert set(_tool("report.generate")["input_schema"]["required"]) == {
        "platform",
        "corp_id",
        "template_id",
        "report_title",
    }
    assert _tool("report.get_task")["input_schema"]["required"] == ["platform", "task_id"]


def test_robot_tools_schema():
    assert {tool["name"] for tool in TOOLS if tool["name"].startswith("robot.")} == {
        "robot.send",
        "robot.broadcast",
        "robot.query_history",
    }
    assert "group_ids" in _tool("robot.broadcast")["input_schema"]["required"]
    assert "corp_id" in _tool("robot.query_history")["input_schema"]["required"]
    assert "platform" in _tool("robot.query_history")["input_schema"]["required"]