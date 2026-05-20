from __future__ import annotations

from src.cli.registry import COMMANDS
from src.router.mcp_router import TOOLS


def test_cli_business_commands_map_to_registered_mcp_tools() -> None:
    tool_names = {tool["name"] for tool in TOOLS}
    business_tools = {command.mcp_tool_name for command in COMMANDS if command.operation_type == "business"}

    assert business_tools
    assert business_tools <= tool_names


def test_no_mcp_tool_is_missing_from_cli_business_mapping() -> None:
    tool_names = {tool["name"] for tool in TOOLS}
    business_tools = {command.mcp_tool_name for command in COMMANDS if command.operation_type == "business"}

    assert tool_names <= business_tools
