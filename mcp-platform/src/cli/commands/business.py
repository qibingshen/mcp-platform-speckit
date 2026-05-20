"""业务命令通用执行。"""
from __future__ import annotations

from argparse import Namespace
from typing import Any

from src.cli.client import CLIClient
from src.cli.context import CLIExecutionContext
from src.cli.output import CLIResult
from src.cli.registry import CLICommandDefinition
from src.cli.validators import compact_none, load_json_argument, validate_platform


def execute_business(args: Namespace, context: CLIExecutionContext, command: CLICommandDefinition) -> CLIResult:
    payload = _payload_from_args(args, command)
    client = CLIClient(context)
    result = client.call_tool(command.mcp_tool_name or "", payload)
    return CLIResult(
        ok=True,
        command=command.path,
        operation_type=command.operation_type,
        trace_id=context.trace_id,
        data=result,
    )


def _payload_from_args(args: Namespace, command: CLICommandDefinition) -> dict[str, Any]:
    payload: dict[str, Any] = {}
    for argument in command.arguments:
        value = getattr(args, argument.name, None)
        if argument.name == "platform" and value:
            value = validate_platform(value)
        if argument.name.endswith("_file") and value:
            target_name = argument.name.removesuffix("_file")
            payload[target_name] = load_json_argument(value)
            continue
        if argument.name in {"edits", "rows", "columns", "data_source_config"} and value:
            value = load_json_argument(value)
        if argument.name == "group_ids" and isinstance(value, str):
            value = [item.strip() for item in value.split(",") if item.strip()]
        payload[argument.maps_to or argument.name] = value
    return compact_none(payload)
