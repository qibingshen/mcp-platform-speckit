"""CLI 命令契约注册表。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

OperationType = Literal["admin", "business", "diagnostic", "config"]
RiskLevel = Literal["read", "write", "dangerous"]


@dataclass(frozen=True, slots=True)
class CLIArgumentDefinition:
    name: str
    flag: str
    type: str = "string"
    required: bool = False
    sensitive: bool = False
    choices: tuple[str, ...] = ()
    default: Any = None
    maps_to: str | None = None
    help: str = ""


@dataclass(frozen=True, slots=True)
class CLICommandDefinition:
    group: str
    name: str
    description: str
    operation_type: OperationType
    arguments: tuple[CLIArgumentDefinition, ...] = field(default_factory=tuple)
    requires_auth: bool = False
    risk_level: RiskLevel = "read"
    mcp_tool_name: str | None = None

    @property
    def path(self) -> str:
        return f"{self.group} {self.name}"


def arg(
    name: str,
    flag: str,
    *,
    type: str = "string",
    required: bool = False,
    sensitive: bool = False,
    choices: tuple[str, ...] = (),
    default: Any = None,
    maps_to: str | None = None,
    help: str = "",
) -> CLIArgumentDefinition:
    return CLIArgumentDefinition(name, flag, type, required, sensitive, choices, default, maps_to, help)


def cmd(
    group: str,
    name: str,
    description: str,
    operation_type: OperationType,
    arguments: tuple[CLIArgumentDefinition, ...] = (),
    *,
    requires_auth: bool = False,
    risk_level: RiskLevel = "read",
    mcp_tool_name: str | None = None,
) -> CLICommandDefinition:
    return CLICommandDefinition(
        group=group,
        name=name,
        description=description,
        operation_type=operation_type,
        arguments=arguments,
        requires_auth=requires_auth,
        risk_level=risk_level,
        mcp_tool_name=mcp_tool_name,
    )


PLATFORM_ARGS = (
    arg("platform", "--platform", required=True, choices=("dingtalk", "feishu"), help="目标平台"),
    arg("corp_id", "--corp-id", help="企业标识"),
)

TASK_ARGS = (
    arg("platform", "--platform", required=True, choices=("dingtalk", "feishu")),
    arg("task_id", "--task-id", required=True),
)

COMMANDS: tuple[CLICommandDefinition, ...] = (
    cmd("service", "status", "查看核心服务、就绪状态和文档服务状态", "diagnostic"),
    cmd("service", "health", "查看核心服务存活状态", "diagnostic"),
    cmd("service", "ready", "查看核心服务就绪状态", "diagnostic"),
    cmd("service", "start", "本地启动 MCP 服务", "admin", risk_level="write"),
    cmd("service", "stop", "停止受管 MCP 服务", "admin", risk_level="dangerous"),
    cmd("service", "restart", "重启受管 MCP 服务", "admin", risk_level="dangerous"),
    cmd("service", "cleanup", "触发受保护内部清理", "admin", risk_level="dangerous"),
    cmd("config", "init", "初始化本地配置文件", "config", risk_level="write"),
    cmd("config", "set", "快速写入平台配置", "config", risk_level="write"),
    cmd("config", "show", "查看脱敏后的配置摘要", "config"),
    cmd("config", "validate", "校验配置文件结构", "config"),
    cmd("config", "credential-status", "查看平台凭证配置状态", "diagnostic"),
    cmd(
        "document",
        "create",
        "创建云文档",
        "business",
        PLATFORM_ARGS
        + (
            arg("title", "--title", required=True),
            arg("dir_path", "--dir-path"),
            arg("operator_id", "--operator-id"),
        ),
        requires_auth=True,
        risk_level="write",
        mcp_tool_name="document.create",
    ),
    cmd(
        "document",
        "edit",
        "写入或修改云文档内容",
        "business",
        PLATFORM_ARGS + (arg("doc_id", "--doc-id", required=True), arg("edits", "--edits")),
        requires_auth=True,
        risk_level="write",
        mcp_tool_name="document.edit",
    ),
    cmd(
        "document",
        "table",
        "在文档中插入表格",
        "business",
        PLATFORM_ARGS + (arg("doc_id", "--doc-id", required=True), arg("rows", "--rows", required=True)),
        requires_auth=True,
        risk_level="write",
        mcp_tool_name="document.insert_table",
    ),
    cmd(
        "document",
        "permission",
        "设置文档权限",
        "business",
        PLATFORM_ARGS + (arg("doc_id", "--doc-id", required=True), arg("member_id", "--member-id", required=True)),
        requires_auth=True,
        risk_level="dangerous",
        mcp_tool_name="document.set_permission",
    ),
    cmd(
        "document",
        "move",
        "移动归档文档",
        "business",
        PLATFORM_ARGS
        + (
            arg("doc_id", "--doc-id", required=True),
            arg("target_dir_path", "--target-dir-path", required=True),
        ),
        requires_auth=True,
        risk_level="dangerous",
        mcp_tool_name="document.move",
    ),
    cmd(
        "document",
        "export",
        "导出文档",
        "business",
        PLATFORM_ARGS + (arg("doc_id", "--doc-id", required=True), arg("format", "--format", default="pdf")),
        requires_auth=True,
        mcp_tool_name="document.export",
    ),
    cmd(
        "document",
        "export-status",
        "查询文档导出任务",
        "business",
        TASK_ARGS,
        requires_auth=True,
        mcp_tool_name="document.export_task_status",
    ),
    cmd(
        "report",
        "generate",
        "创建报告生成任务",
        "business",
        PLATFORM_ARGS
        + (
            arg("template_id", "--template-id", required=True),
            arg("report_title", "--report-title", required=True),
        ),
        requires_auth=True,
        risk_level="write",
        mcp_tool_name="report.generate",
    ),
    cmd(
        "report",
        "status",
        "查询报告任务状态",
        "business",
        TASK_ARGS,
        requires_auth=True,
        mcp_tool_name="report.get_task",
    ),
    cmd(
        "robot",
        "send",
        "发送机器人消息",
        "business",
        PLATFORM_ARGS + (arg("group_id", "--group-id", required=True), arg("content", "--content", required=True)),
        requires_auth=True,
        risk_level="write",
        mcp_tool_name="robot.send",
    ),
    cmd(
        "robot",
        "broadcast",
        "广播机器人消息",
        "business",
        PLATFORM_ARGS + (arg("group_ids", "--group-ids", required=True), arg("content", "--content", required=True)),
        requires_auth=True,
        risk_level="dangerous",
        mcp_tool_name="robot.broadcast",
    ),
    cmd(
        "robot",
        "history",
        "查询机器人会话历史",
        "business",
        PLATFORM_ARGS,
        requires_auth=True,
        mcp_tool_name="robot.query_history",
    ),
    cmd("docs", "status", "查看 Swagger 文档服务状态", "diagnostic"),
    cmd("docs", "enable", "开启 Swagger 文档服务配置", "config", risk_level="write"),
    cmd("docs", "disable", "关闭 Swagger 文档服务配置", "config", risk_level="write"),
    cmd("docs", "port", "修改 Swagger 文档服务端口", "config", risk_level="write"),
    cmd("docs", "path", "修改 Swagger 文档访问路径", "config", risk_level="write"),
    cmd("docs", "openapi", "获取 Swagger OpenAPI JSON", "diagnostic"),
    cmd(
        "test",
        "run",
        "运行智能测试任务",
        "business",
        (
            arg("type", "--type", required=True, help="测试类型，逗号分隔：swagger,performance,ui"),
            arg("target_url", "--target-url"),
            arg("swagger_file", "--swagger-file"),
            arg("environment", "--environment", default="test"),
            arg("concurrency", "--concurrency", default="1"),
            arg("duration", "--duration"),
            arg("request_total", "--request-total"),
            arg("max_rate", "--max-rate"),
            arg("requirement", "--requirement"),
            arg("report_mode", "--report-mode", default="brief", choices=("brief", "full", "custom")),
            arg(
                "risk_policy",
                "--risk-policy",
                default="skip_dangerous",
                choices=("skip_dangerous", "confirm_required", "allow_explicit"),
            ),
        ),
        requires_auth=False,
        risk_level="write",
        mcp_tool_name="test.run",
    ),
    cmd(
        "test",
        "status",
        "查询智能测试任务状态",
        "business",
        (arg("task_id", "--task-id", required=True),),
        mcp_tool_name="test.get_task",
    ),
    cmd(
        "test",
        "control",
        "控制智能测试任务",
        "business",
        (
            arg("task_id", "--task-id", required=True),
            arg("action", "--action", required=True, choices=("pause", "terminate", "retry")),
            arg("reason", "--reason"),
        ),
        risk_level="write",
        mcp_tool_name="test.control",
    ),
    cmd(
        "test",
        "reports",
        "查询智能测试历史报告",
        "business",
        (arg("task_id", "--task-id"), arg("limit", "--limit", default="20")),
        mcp_tool_name="test.list_reports",
    ),
    cmd(
        "test",
        "deliver",
        "投递智能测试报告",
        "business",
        (
            arg("report_id", "--report-id", required=True),
            arg(
                "delivery_type",
                "--delivery-type",
                required=True,
                choices=("robot_group", "online_document", "export_file"),
            ),
            arg("platform", "--platform", required=True, choices=("dingtalk", "feishu")),
            arg("corp_id", "--corp-id"),
            arg("target", "--target", required=True),
        ),
        requires_auth=True,
        risk_level="write",
        mcp_tool_name="test.deliver_report",
    ),
    cmd("diagnostics", "logs", "查看日志和审计摘要", "diagnostic"),
    cmd("diagnostics", "connectivity", "执行连通性检测", "diagnostic"),
    cmd("diagnostics", "permission", "执行权限自检", "diagnostic"),
    cmd("diagnostics", "recent-failures", "查看最近失败请求", "diagnostic"),
)


def command_by_path(group: str, name: str) -> CLICommandDefinition:
    for command in COMMANDS:
        if command.group == group and command.name == name:
            return command
    raise KeyError(f"unknown command: {group} {name}")
