"""机器人命令意图识别。

支持以 / 开头的精确命令和关键词兜底匹配。
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class ParsedCommand:
    command: str  # "help" / "report.daily" / "doc.create" / "echo" / "unknown"
    args: dict[str, str]
    raw_text: str


_KEYWORD_MAP = [
    (re.compile(r"^/?help$|^帮助$", re.I), "help"),
    (re.compile(r"^/?ping$"), "ping"),
    (re.compile(r"^/?日报$|^/?daily$", re.I), "report.daily"),
    (re.compile(r"^/?周报$|^/?weekly$", re.I), "report.weekly"),
    (re.compile(r"^/?meeting$|^纪要$", re.I), "report.meeting"),
    (re.compile(r"^/?status\s+(\w+)", re.I), "report.status"),
]


def parse_command(text: str) -> ParsedCommand:
    text = (text or "").strip()
    for pat, cmd in _KEYWORD_MAP:
        m = pat.match(text)
        if m:
            args: dict[str, str] = {}
            if m.groups():
                args["task_id"] = m.group(1)
            return ParsedCommand(command=cmd, args=args, raw_text=text)
    return ParsedCommand(command="unknown", args={}, raw_text=text)
