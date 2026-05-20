"""CLI 参数校验与敏感字段处理。"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.cli.errors import EXIT_USAGE, CLIError

SENSITIVE_KEYS = ("secret", "token", "password", "api_key", "bearer")


class CLIValidationError(CLIError):
    def __init__(self, message: str, *, field: str | None = None) -> None:
        details = {"field": field} if field else {}
        super().__init__(
            code="invalid_argument",
            message=message,
            exit_code=EXIT_USAGE,
            category="validation",
            retryable=False,
            details=details,
            next_steps=["检查命令帮助中的参数说明后重新执行"],
        )


def validate_platform(value: str) -> str:
    if value not in {"dingtalk", "feishu"}:
        raise CLIValidationError("platform 必须为 dingtalk 或 feishu", field="platform")
    return value


def validate_port(value: str | int) -> int:
    try:
        port = int(value)
    except (TypeError, ValueError) as exc:
        raise CLIValidationError("端口必须是 1 到 65535 之间的整数", field="port") from exc
    if port < 1 or port > 65535:
        raise CLIValidationError("端口必须是 1 到 65535 之间的整数", field="port")
    return port


def load_json_argument(value: str | None) -> Any:
    if not value:
        return None
    candidate = Path(value)
    text = candidate.read_text(encoding="utf-8") if candidate.exists() else value
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise CLIValidationError(f"JSON 参数格式错误：{exc.msg}") from exc


def redact_sensitive(value: Any) -> Any:
    if isinstance(value, dict):
        redacted: dict[str, Any] = {}
        for key, item in value.items():
            if any(marker in key.lower() for marker in SENSITIVE_KEYS):
                redacted[key] = "***"
            else:
                redacted[key] = redact_sensitive(item)
        return redacted
    if isinstance(value, list):
        return [redact_sensitive(item) for item in value]
    return value


def compact_none(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if value is not None}
