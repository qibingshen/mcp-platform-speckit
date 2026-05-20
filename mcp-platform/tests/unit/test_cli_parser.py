from __future__ import annotations

import pytest

from src.cli.main import build_parser


def test_top_level_help_contains_command_groups(capsys) -> None:
    parser = build_parser()

    with pytest.raises(SystemExit) as exc:
        parser.parse_args(["--help"])

    assert exc.value.code == 0
    output = capsys.readouterr().out
    for group in ["service", "config", "document", "report", "robot", "docs", "diagnostics"]:
        assert group in output


def test_document_create_parses_required_arguments() -> None:
    parser = build_parser()

    args = parser.parse_args([
        "document",
        "create",
        "--platform",
        "dingtalk",
        "--corp-id",
        "corpDemo",
        "--title",
        "示例文档",
    ])

    assert args.command_group == "document"
    assert args.command_name == "create"
    assert args.platform == "dingtalk"
    assert args.corp_id == "corpDemo"
    assert args.title == "示例文档"


def test_unknown_command_exits_with_error() -> None:
    parser = build_parser()

    with pytest.raises(SystemExit) as exc:
        parser.parse_args(["unknown"])

    assert exc.value.code == 2
