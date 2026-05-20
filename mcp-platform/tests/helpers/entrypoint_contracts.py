"""三入口契约对齐断言工具。"""
from __future__ import annotations

from src.cli.registry import COMMANDS
from src.router.mcp_router import TOOLS


def mcp_tool_names() -> set[str]:
    return {tool["name"] for tool in TOOLS}


def cli_business_tool_names() -> set[str]:
    return {command.mcp_tool_name or "" for command in COMMANDS if command.operation_type == "business"}


def assert_cli_business_tools_match_mcp() -> None:
    assert cli_business_tool_names() == mcp_tool_names()
