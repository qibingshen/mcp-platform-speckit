"""钉钉错误码映射。"""
from __future__ import annotations

from typing import Any

from src.core.errors import (
    AuthError,
    MCPError,
    PermissionDeniedError,
    PlatformAPIError,
    ResourceNotFoundError,
)

# 常见钉钉 subCode/errcode → MCPError
_MAP: dict[str, type[MCPError]] = {
    "InvalidAuthentication": AuthError,
    "AccessDenied.NoPermission": PermissionDeniedError,
    "Forbidden.AccessDenied": PermissionDeniedError,
    "EntityNotExist.Document": ResourceNotFoundError,
    "EntityNotExist.Node": ResourceNotFoundError,
    "ServiceUnavailable": PlatformAPIError,
}


def map_dingtalk_error(code: Any, message: str = "", *, payload: dict | None = None) -> MCPError:
    code_str = str(code or "")
    cls = _MAP.get(code_str, PlatformAPIError)
    err = cls(message or f"DingTalk API 错误：{code_str}", payload=payload or {})
    if "platform_error_code" not in err.payload:
        err.payload["platform_error_code"] = code_str
    err.payload["platform"] = "dingtalk"
    return err
