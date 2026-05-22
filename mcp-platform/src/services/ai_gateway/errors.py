"""AI 网关统一错误模型。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SENSITIVE_DETAIL_KEYS = {"authorization", "token", "access_token", "app_secret", "api_key", "secret"}


@dataclass(slots=True)
class AIGatewayError(Exception):
    """AI 网关可诊断且可脱敏的错误。"""

    code: str
    message: str
    http_status: int = 400
    details: dict[str, Any] = field(default_factory=dict)


def _sanitize_details(details: dict[str, Any]) -> dict[str, Any]:
    sanitized: dict[str, Any] = {}
    for key, value in details.items():
        if key.lower() in SENSITIVE_DETAIL_KEYS:
            continue
        sanitized[key] = value
    return sanitized


def gateway_error_response(error: AIGatewayError, *, trace_id: str | None = None) -> dict[str, Any]:
    """生成统一错误响应载荷。"""
    payload: dict[str, Any] = {
        "error": {
            "code": error.code,
            "message": error.message,
            "details": _sanitize_details(error.details),
        }
    }
    if trace_id:
        payload["traceId"] = trace_id
    return payload
