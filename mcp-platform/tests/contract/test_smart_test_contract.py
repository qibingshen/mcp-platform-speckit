from __future__ import annotations

from src.cli.main import build_parser
from src.cli.registry import COMMANDS
from src.router.mcp_router import TOOLS


def _tool(name: str) -> dict:
    return next(tool for tool in TOOLS if tool["name"] == name)


def test_mcp_registers_smart_test_tools() -> None:
    names = {tool["name"] for tool in TOOLS}

    assert {"test.run", "test.get_task", "test.control", "test.list_reports", "test.deliver_report"} <= names


def test_test_run_schema_supports_local_swagger_and_rate_limit() -> None:
    schema = _tool("test.run")["input_schema"]

    assert schema["required"] == ["test_types"]
    assert "swagger_file" in schema["properties"]
    assert "max_rate_per_second" in schema["properties"]


def test_cli_registers_test_commands() -> None:
    paths = {command.path: command.mcp_tool_name for command in COMMANDS}

    assert paths["test run"] == "test.run"
    assert paths["test status"] == "test.get_task"
    assert paths["test control"] == "test.control"
    assert paths["test reports"] == "test.list_reports"
    assert paths["test deliver"] == "test.deliver_report"


def test_cli_test_run_parses_swagger_file_and_max_rate() -> None:
    args = build_parser().parse_args(
        [
            "test",
            "run",
            "--type",
            "swagger,performance",
            "--swagger-file",
            "openapi.yaml",
            "--duration",
            "10",
            "--max-rate",
            "5",
        ]
    )

    assert args.command_group == "test"
    assert args.command_name == "run"
    assert args.type == "swagger,performance"
    assert args.swagger_file == "openapi.yaml"
    assert args.max_rate == "5"
