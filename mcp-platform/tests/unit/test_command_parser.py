"""单元测试：命令解析。"""
from __future__ import annotations

from src.services.command_parser import parse_command


def test_parse_help():
    assert parse_command("/help").command == "help"
    assert parse_command("帮助").command == "help"


def test_parse_daily():
    assert parse_command("/日报").command == "report.daily"


def test_parse_status_extract_taskid():
    p = parse_command("/status abc123")
    assert p.command == "report.status"
    assert p.args["task_id"] == "abc123"


def test_parse_unknown():
    assert parse_command("早安").command == "unknown"
