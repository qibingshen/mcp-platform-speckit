"""mcp-platform 命令行入口。"""
from __future__ import annotations

import argparse
import importlib
import sys
from collections import defaultdict
from collections.abc import Sequence

from src.cli.context import CLIExecutionContext
from src.cli.errors import EXIT_INTERNAL, CLIError
from src.cli.help_text import EPILOG, GROUP_DESCRIPTIONS
from src.cli.output import CLIErrorInfo, CLIResult, render_result
from src.cli.registry import COMMANDS, CLIArgumentDefinition, CLICommandDefinition, command_by_path
from src.cli.validators import CLIValidationError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mcp-platform",
        description="双平台 MCP 服务命令行工具",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--base-url", default=None, help="核心 MCP 服务地址")
    parser.add_argument("--docs-base-url", default=None, help="Swagger 文档服务地址")
    parser.add_argument("--config", default=None, help="配置文件路径")
    parser.add_argument("--output", choices=("human", "json", "quiet"), default="human", help="输出格式")
    parser.add_argument("--quiet", action="store_true", help="成功时不输出正文")
    parser.add_argument("--log-level", choices=("DEBUG", "INFO", "WARNING", "ERROR"), default="INFO", help="日志级别")
    parser.add_argument("--api-key", default=None, help="内部接口 API Key")
    parser.add_argument("--bearer-token", default=None, help="Bearer Token")
    parser.add_argument("--trace-id", default=None, help="调用链追踪标识")

    group_parsers = parser.add_subparsers(dest="command_group", required=True, metavar="command")
    by_group: dict[str, list[CLICommandDefinition]] = defaultdict(list)
    for command in COMMANDS:
        by_group[command.group].append(command)

    for group, commands in by_group.items():
        group_parser = group_parsers.add_parser(group, help=GROUP_DESCRIPTIONS.get(group, group))
        command_parsers = group_parser.add_subparsers(dest="command_name", required=True, metavar="action")
        for command in commands:
            command_parser = command_parsers.add_parser(
                command.name,
                help=command.description,
                description=command.description,
            )
            _add_command_arguments(command_parser, command)
            command_parser.set_defaults(command_definition=command)
    return parser


def _add_command_arguments(parser: argparse.ArgumentParser, command: CLICommandDefinition) -> None:
    _add_common_command_arguments(parser, command)
    for argument in command.arguments:
        _add_argument(parser, argument)


def _add_common_command_arguments(parser: argparse.ArgumentParser, command: CLICommandDefinition) -> None:
    if command.group == "service" and command.name == "start":
        parser.add_argument("--host", default="127.0.0.1", help="监听地址")
        parser.add_argument("--port", default="3000", help="监听端口")
    if command.group == "service" and command.name == "cleanup":
        parser.add_argument("--target", choices=("audit_log", "conversation", "all"), default="all", help="清理目标")
    if command.group == "config" and command.name == "init":
        parser.add_argument("--yes", action="store_true", help="覆盖已有配置")
    if command.group == "config" and command.name == "set":
        parser.add_argument("--platform", required=True, choices=("dingtalk", "feishu"), help="目标平台")
        parser.add_argument("--corp-id", default=None, help="钉钉 corp_id")
        parser.add_argument("--app-id", default=None, help="飞书 app_id")
        parser.add_argument("--app-key", default=None, help="钉钉 app_key")
        parser.add_argument("--app-secret", default=None, help="应用密钥；未提供时交互输入")
        parser.add_argument("--verification-token", default=None, help="飞书 verification_token")
        parser.add_argument("--agent-id", default=None, help="钉钉 agent_id")
        parser.add_argument("--archive-dir-path", default=None, help="归档目录")
    if command.group == "config" and command.name == "credential-status":
        parser.add_argument("--platform", required=True, choices=("dingtalk", "feishu"), help="目标平台")
    if command.group == "docs" and command.name == "port":
        parser.add_argument("--port", required=True, help="Swagger 文档端口")
    if command.group == "docs" and command.name == "path":
        parser.add_argument("--path", required=True, help="Swagger 访问路径")
    if command.group == "diagnostics" and command.name in {"logs", "recent-failures"}:
        parser.add_argument("--limit", default="50", help="最多返回条数")


def _add_argument(parser: argparse.ArgumentParser, argument: CLIArgumentDefinition) -> None:
    kwargs: dict[str, object] = {"required": argument.required, "help": argument.help or argument.name}
    if argument.choices:
        kwargs["choices"] = argument.choices
    if argument.default is not None:
        kwargs["default"] = argument.default
    parser.add_argument(argument.flag, dest=argument.name, **kwargs)


def run(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    context = CLIExecutionContext.from_args(args)
    command = getattr(args, "command_definition", None) or command_by_path(args.command_group, args.command_name)
    try:
        result = _dispatch(args, context, command)
    except CLIValidationError as exc:
        result = _error_result(command, context, exc)
    except CLIError as exc:
        result = _error_result(command, context, exc)
    except Exception as exc:  # noqa: BLE001
        error = CLIError("internal_error", str(exc), EXIT_INTERNAL, "internal", retryable=False)
        result = _error_result(command, context, error)
    body = render_result(result, context.output_mode)
    if body:
        stream = sys.stderr if not result.ok else sys.stdout
        print(body, file=stream)
    return result.exit_code


def _dispatch(args: argparse.Namespace, context: CLIExecutionContext, command: CLICommandDefinition) -> CLIResult:
    module_name = command.group
    if command.group in {"document", "report", "robot"}:
        module_name = command.group
    module = importlib.import_module(f"src.cli.commands.{module_name}")
    return module.execute(args, context, command)


def _error_result(command: CLICommandDefinition, context: CLIExecutionContext, error: CLIError) -> CLIResult:
    return CLIResult(
        ok=False,
        command=command.path,
        operation_type=command.operation_type,
        trace_id=context.trace_id,
        error=CLIErrorInfo(
            code=error.code,
            message=error.message,
            category=error.category,
            retryable=error.retryable,
            details=error.details,
        ),
        next_steps=error.next_steps,
        exit_code=error.exit_code,
    )


def main() -> None:
    raise SystemExit(run())


if __name__ == "__main__":
    main()
