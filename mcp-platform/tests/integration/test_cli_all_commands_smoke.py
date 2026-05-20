from __future__ import annotations

import pytest

from src.cli.main import build_parser


@pytest.mark.parametrize(
    "argv",
    [
        ["service", "status"],
        ["service", "health"],
        ["service", "ready"],
        ["service", "cleanup"],
        ["config", "init"],
        ["config", "show"],
        ["config", "validate"],
        ["config", "credential-status", "--platform", "dingtalk"],
        ["docs", "status"],
        ["docs", "enable"],
        ["docs", "disable"],
        ["docs", "port", "--port", "8080"],
        ["docs", "path", "--path", "/swagger"],
        ["docs", "openapi"],
        ["diagnostics", "logs"],
        ["diagnostics", "connectivity"],
        ["diagnostics", "permission"],
        ["diagnostics", "recent-failures"],
        ["document", "create", "--platform", "dingtalk", "--corp-id", "corpDemo", "--title", "示例"],
        ["document", "edit", "--platform", "dingtalk", "--corp-id", "corpDemo", "--doc-id", "doc-1"],
        ["document", "table", "--platform", "dingtalk", "--corp-id", "corpDemo", "--doc-id", "doc-1", "--rows", "[]"],
        [
            "document", "permission", "--platform", "dingtalk", "--corp-id", "corpDemo",
            "--doc-id", "doc-1", "--member-id", "u1",
        ],
        [
            "document", "move", "--platform", "dingtalk", "--corp-id", "corpDemo",
            "--doc-id", "doc-1", "--target-dir-path", "/归档",
        ],
        ["document", "export", "--platform", "dingtalk", "--corp-id", "corpDemo", "--doc-id", "doc-1"],
        ["document", "export-status", "--platform", "dingtalk", "--task-id", "task-1"],
        [
            "report", "generate", "--platform", "dingtalk", "--corp-id", "corpDemo",
            "--template-id", "daily", "--report-title", "日报",
        ],
        ["report", "status", "--platform", "dingtalk", "--task-id", "task-1"],
        ["robot", "send", "--platform", "dingtalk", "--corp-id", "corpDemo", "--group-id", "g1", "--content", "hello"],
        [
            "robot", "broadcast", "--platform", "dingtalk", "--corp-id", "corpDemo",
            "--group-ids", "g1,g2", "--content", "hello",
        ],
        ["robot", "history", "--platform", "dingtalk", "--corp-id", "corpDemo"],
    ],
)
def test_cli_commands_parse(argv: list[str]) -> None:
    args = build_parser().parse_args(argv)

    assert args.command_group
    assert args.command_name
