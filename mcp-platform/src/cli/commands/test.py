"""智能测试中心 CLI 命令。"""

from __future__ import annotations

from argparse import Namespace
from typing import Any

from src.cli.client import CLIClient
from src.cli.context import CLIExecutionContext
from src.cli.output import CLIResult
from src.cli.registry import CLICommandDefinition
from src.cli.validators import compact_none, validate_platform


def execute(args: Namespace, context: CLIExecutionContext, command: CLICommandDefinition) -> CLIResult:
    payload = _payload(args, command)
    result = CLIClient(context).call_tool(command.mcp_tool_name or "", payload)
    return CLIResult(
        ok=True, command=command.path, operation_type=command.operation_type, trace_id=context.trace_id, data=result
    )


def _payload(args: Namespace, command: CLICommandDefinition) -> dict[str, Any]:
    if command.name == "run":
        return compact_none(
            {
                "test_types": [item.strip() for item in args.type.split(",") if item.strip()],
                "target_url": args.target_url,
                "swagger_file": args.swagger_file,
                "environment": args.environment,
                "concurrency": _int_or_none(args.concurrency) or 1,
                "duration_seconds": _int_or_none(args.duration),
                "request_total": _int_or_none(args.request_total),
                "max_rate_per_second": _int_or_none(args.max_rate),
                "requirement": args.requirement,
                "report_mode": args.report_mode,
                "risk_policy": args.risk_policy,
            }
        )
    if command.name == "status":
        return {"task_id": args.task_id}
    if command.name == "control":
        return compact_none({"task_id": args.task_id, "action": args.action, "reason": args.reason})
    if command.name == "reports":
        return compact_none({"task_id": args.task_id, "limit": _int_or_none(args.limit) or 20})
    if command.name == "deliver":
        platform = validate_platform(args.platform)
        return compact_none(
            {
                "report_id": args.report_id,
                "delivery_type": args.delivery_type,
                "platform": platform,
                "corp_id": args.corp_id,
                "target": args.target,
            }
        )
    return {}


def _int_or_none(value: Any) -> int | None:
    if value in {None, ""}:
        return None
    return int(value)
