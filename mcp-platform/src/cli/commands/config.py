"""配置管理命令。"""
from __future__ import annotations

from argparse import Namespace
from getpass import getpass

from pydantic import ValidationError

from src.cli.config_writer import config_summary, read_config, upsert_platform_config, write_config
from src.cli.context import CLIExecutionContext
from src.cli.errors import EXIT_USAGE, CLIError
from src.cli.output import CLIResult
from src.cli.registry import CLICommandDefinition
from src.cli.validators import redact_sensitive, validate_platform
from src.core.config import AppConfig


def execute(args: Namespace, context: CLIExecutionContext, command: CLICommandDefinition) -> CLIResult:
    if command.name == "show":
        data = config_summary(context.config_path)
    elif command.name == "validate":
        data = _validate(context)
    elif command.name == "credential-status":
        data = _credential_status(args, context)
    elif command.name == "init":
        data = _init(args, context)
    else:
        data = _set(args, context)
    return CLIResult(True, command.path, command.operation_type, context.trace_id, data=data)


def _validate(context: CLIExecutionContext) -> dict:
    try:
        AppConfig.model_validate(read_config(context.config_path))
    except ValidationError as exc:
        raise CLIError(
            "invalid_config",
            "配置校验失败",
            EXIT_USAGE,
            "validation",
            details={"errors": exc.errors()},
        ) from exc
    return {"status": "valid", "config_path": str(context.config_path)}


def _credential_status(args: Namespace, context: CLIExecutionContext) -> dict:
    platform = validate_platform(getattr(args, "platform", "dingtalk"))
    data = read_config(context.config_path)
    entries = data.get(platform, [])
    return {
        "platform": platform,
        "configured": bool(entries),
        "count": len(entries) if isinstance(entries, list) else 0,
    }


def _init(args: Namespace, context: CLIExecutionContext) -> dict:
    if context.config_path.exists() and not getattr(args, "yes", False):
        return {
            "status": "exists",
            "config_path": str(context.config_path),
            "next": "使用 --yes 覆盖或使用 config set 更新",
        }
    data = {"global_settings": {"log_level": "INFO"}, "dingtalk": [], "feishu": []}
    write_config(context.config_path, data)
    return {"status": "created", "config_path": str(context.config_path)}


def _set(args: Namespace, context: CLIExecutionContext) -> dict:
    platform = validate_platform(args.platform)
    if platform == "dingtalk":
        values = {
            "corp_id": args.corp_id,
            "app_key": args.app_key,
            "app_secret": args.app_secret or getpass("钉钉 app_secret: "),
            "agent_id": args.agent_id,
            "archive_dir_path": args.archive_dir_path or "/mcp-archive",
        }
    else:
        values = {
            "feishu_app_id": args.app_id,
            "feishu_app_secret": args.app_secret or getpass("飞书 app_secret: "),
            "feishu_verification_token": args.verification_token or getpass("飞书 verification_token: "),
            "feishu_archive_dir_path": args.archive_dir_path or "/mcp-archive",
        }
    data = upsert_platform_config(
        context.config_path,
        platform,
        {k: v for k, v in values.items() if v is not None},
    )
    return {"status": "updated", "config_path": str(context.config_path), "summary": redact_sensitive(data)}
