"""CLI 交互式输入辅助。"""
from __future__ import annotations

import getpass


def prompt_value(label: str, *, sensitive: bool = False, default: str | None = None) -> str:
    prompt = f"{label}"
    if default:
        prompt += f" [{default}]"
    prompt += ": "
    value = getpass.getpass(prompt) if sensitive else input(prompt)
    return value or default or ""
