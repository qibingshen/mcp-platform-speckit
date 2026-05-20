"""CLI 统一输出渲染。"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Literal

OutputMode = Literal["human", "json", "quiet"]


@dataclass(slots=True)
class CLIErrorInfo:
    code: str
    message: str
    category: str | None = None
    retryable: bool | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"code": self.code, "message": self.message}
        if self.category is not None:
            payload["category"] = self.category
        if self.retryable is not None:
            payload["retryable"] = self.retryable
        if self.details:
            payload["details"] = self.details
        return payload


@dataclass(slots=True)
class CLIResult:
    ok: bool
    command: str
    operation_type: str
    trace_id: str
    data: Any = None
    error: CLIErrorInfo | None = None
    warnings: list[str] = field(default_factory=list)
    next_steps: list[str] = field(default_factory=list)
    exit_code: int = 0

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "ok": self.ok,
            "command": self.command,
            "operation_type": self.operation_type,
            "trace_id": self.trace_id,
        }
        if self.ok:
            payload["data"] = self.data
        if self.error is not None:
            payload["error"] = self.error.to_dict()
        payload["warnings"] = self.warnings
        payload["next_steps"] = self.next_steps
        payload["exit_code"] = self.exit_code
        return payload


def render_result(result: CLIResult, output: OutputMode) -> str:
    if output == "quiet" and result.ok:
        return ""
    if output == "json" or output == "quiet":
        return json.dumps(result.to_dict(), ensure_ascii=False, indent=2)
    return _render_human(result)


def _render_human(result: CLIResult) -> str:
    lines: list[str] = []
    if result.ok:
        lines.append(f"成功: {result.command}")
        if result.data not in (None, {}, []):
            lines.append(json.dumps(result.data, ensure_ascii=False, indent=2))
    else:
        lines.append(f"失败: {result.command}")
        if result.error:
            lines.append(f"错误码: {result.error.code}")
            lines.append(f"原因: {result.error.message}")
        lines.append(f"退出码: {result.exit_code}")
    lines.append(f"trace_id: {result.trace_id}")
    if result.warnings:
        lines.append("警告:")
        lines.extend(f"- {item}" for item in result.warnings)
    if result.next_steps:
        lines.append("下一步:")
        lines.extend(f"- {item}" for item in result.next_steps)
    return "\n".join(lines)
