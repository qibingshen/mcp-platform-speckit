from __future__ import annotations

from src.cli.registry import COMMANDS


def test_cli_command_registry_has_stable_groups() -> None:
    groups = {command.group for command in COMMANDS}

    assert groups == {"service", "config", "document", "report", "robot", "docs", "test", "diagnostics"}


def test_business_commands_have_mcp_tool_name() -> None:
    business = [command for command in COMMANDS if command.operation_type == "business"]

    assert business
    assert all(command.mcp_tool_name for command in business)


def test_command_descriptions_are_chinese() -> None:
    assert all(command.description for command in COMMANDS)
    assert any("服务" in command.description for command in COMMANDS)
