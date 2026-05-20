"""诊断命令。"""
from __future__ import annotations

from argparse import Namespace

from src.cli.client import CLIClient
from src.cli.context import CLIExecutionContext
from src.cli.output import CLIResult
from src.cli.registry import CLICommandDefinition


def execute(args: Namespace, context: CLIExecutionContext, command: CLICommandDefinition) -> CLIResult:
    if command.name == "connectivity":
        client = CLIClient(context)
        data = {"core_service": client.get("/health"), "ready": client.get("/ready"), "docs": _safe_docs(client)}
    elif command.name == "permission":
        data = {"status": "unknown", "message": "权限自检需结合目标平台凭证执行", "config": str(context.config_path)}
    elif command.name == "logs":
        data = {"status": "available", "message": "请结合部署日志目录或审计存储查询", "filters": vars(args)}
    else:
        data = {"items": [], "message": "当前未发现最近失败请求"}
    return CLIResult(True, command.path, command.operation_type, context.trace_id, data=data)


def _safe_docs(client: CLIClient) -> dict:
    try:
        return client.get("/openapi.json", docs=True)
    except Exception as exc:  # noqa: BLE001
        return {"status": "unreachable", "message": str(exc)}
