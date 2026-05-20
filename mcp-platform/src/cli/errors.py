"""CLI 错误和退出码定义。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

EXIT_USAGE = 2
EXIT_SERVICE_UNAVAILABLE = 3
EXIT_PERMISSION = 4
EXIT_PLATFORM = 5
EXIT_CANCELLED = 6
EXIT_INTERNAL = 10


@dataclass(slots=True)
class CLIError(Exception):
    """可转换为 CLI 统一输出的错误。"""

    code: str
    message: str
    exit_code: int = EXIT_INTERNAL
    category: str = "internal"
    retryable: bool = False
    details: dict[str, Any] = field(default_factory=dict)
    next_steps: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        return self.message
