"""飞书错误码映射。"""
from __future__ import annotations

from typing import Any

from src.core.errors import (
    AuthError,
    MCPError,
    PermissionDeniedError,
    PlatformAPIError,
    ResourceNotFoundError,
)

# spec 映射：平台原始错误码不得直接暴露给上层调用方。
_MAP: dict[int, type[MCPError]] = {
    99991663: ResourceNotFoundError,
    99991664: AuthError,
    1254000: PermissionDeniedError,
    1254200: PermissionDeniedError,
    1254002: ResourceNotFoundError,
}


def map_feishu_error(code: Any, message: str = "", *, payload: dict | None = None) -> MCPError:
    if isinstance(code, dict):
        payload = payload or code
        message = message or str(code.get("msg") or code.get("message") or "")
        code = code.get("code")
    try:
        code_int = int(code)
    except (TypeError, ValueError):
        code_int = -1
    cls = _MAP.get(code_int, PlatformAPIError)
    err = cls(message or f"Feishu API 错误：{code_int}", payload=payload or {})
    err.payload["platform_error_code"] = str(code_int)
    err.payload["platform"] = "feishu"
    return err
