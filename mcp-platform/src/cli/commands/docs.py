"""Swagger 文档服务管理命令。"""
from __future__ import annotations

from argparse import Namespace

from src.cli.client import CLIClient
from src.cli.config_writer import read_config, write_config
from src.cli.context import CLIExecutionContext
from src.cli.output import CLIResult
from src.cli.registry import CLICommandDefinition
from src.cli.validators import validate_port


def execute(args: Namespace, context: CLIExecutionContext, command: CLICommandDefinition) -> CLIResult:
    if command.name == "status":
        data = _status(context)
    elif command.name == "openapi":
        data = CLIClient(context).get("/openapi.json", docs=True)
    else:
        data = _mutate_config(args, context, command.name)
    return CLIResult(True, command.path, command.operation_type, context.trace_id, data=data)


def _status(context: CLIExecutionContext) -> dict:
    try:
        openapi = CLIClient(context).get("/openapi.json", docs=True)
        return {
            "status": "ok",
            "docs_base_url": context.target.docs_base_url,
            "title": openapi.get("info", {}).get("title"),
        }
    except Exception as exc:  # noqa: BLE001
        return {"status": "unreachable", "docs_base_url": context.target.docs_base_url, "message": str(exc)}


def _mutate_config(args: Namespace, context: CLIExecutionContext, name: str) -> dict:
    data = read_config(context.config_path)
    settings = data.setdefault("global_settings", {})
    if name == "enable":
        settings["swagger_docs_enabled"] = True
    elif name == "disable":
        settings["swagger_docs_enabled"] = False
    elif name == "port":
        settings["swagger_docs_port"] = validate_port(args.port)
    elif name == "path":
        settings["swagger_docs_paths"] = [args.path]
    write_config(context.config_path, data)
    return {
        "status": "updated",
        "config_path": str(context.config_path),
        "effect": "restart_required",
        "verify": "mcp-platform docs status",
    }
