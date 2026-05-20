"""统一错误模型 + FastAPI 异常处理器。"""
from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .tracing import get_trace_id

_GLOBAL_ERROR_CODES: list[dict[str, Any]] = [
    {
        "code": "missing_required_field",
        "http_status": 400,
        "category": "validation",
        "retryable": False,
        "description": "A required request field is missing or empty.",
    },
    {
        "code": "invalid_platform",
        "http_status": 400,
        "category": "validation",
        "retryable": False,
        "description": "The requested platform is not one of the configured supported platforms.",
    },
    {
        "code": "platform_disabled",
        "http_status": 400,
        "category": "validation",
        "retryable": False,
        "description": "The requested platform is supported by the service but disabled by configuration.",
    },
    {
        "code": "unauthorized",
        "http_status": 401,
        "category": "auth",
        "retryable": False,
        "description": "Authentication credentials are missing, malformed, expired, or invalid.",
    },
    {
        "code": "permission_denied",
        "http_status": 403,
        "category": "permission",
        "retryable": False,
        "description": "The caller is authenticated but does not have permission for the requested operation.",
    },
    {
        "code": "resource_not_found",
        "http_status": 404,
        "category": "validation",
        "retryable": False,
        "description": "The requested document, task, conversation, or route does not exist.",
    },
    {
        "code": "rate_limit_exceeded",
        "http_status": 429,
        "category": "capacity",
        "retryable": True,
        "description": "The local service or downstream office platform rate limit has been reached.",
    },
    {
        "code": "platform_api_error",
        "http_status": 502,
        "category": "platform",
        "retryable": True,
        "description": "The downstream DingTalk or Feishu platform returned an error or unavailable response.",
    },
    {
        "code": "sse_capacity_exceeded",
        "http_status": 503,
        "category": "capacity",
        "retryable": True,
        "description": "The SSE event stream capacity is exhausted.",
    },
    {
        "code": "internal_error",
        "http_status": 500,
        "category": "internal",
        "retryable": False,
        "description": "An unexpected internal service error occurred.",
    },
]


def global_error_codes() -> list[dict[str, Any]]:
    return [item.copy() for item in _GLOBAL_ERROR_CODES]


class MCPError(Exception):
    """所有业务错误的基类。"""

    error_code: str = "internal_error"
    http_status: int = 500

    def __init__(
        self,
        message: str,
        *,
        payload: dict[str, Any] | None = None,
        error_code: str | None = None,
        http_status: int | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.payload = payload or {}
        if error_code is not None:
            self.error_code = error_code
        if http_status is not None:
            self.http_status = http_status

    def to_dict(self) -> dict[str, Any]:
        body = {"error": self.error_code, "message": self.message}
        if self.payload:
            body.update(self.payload)
        if (tid := get_trace_id()):
            body["trace_id"] = tid
        return body


class MissingRequiredFieldError(MCPError):
    error_code = "missing_required_field"
    http_status = 400


class InvalidPlatformError(MCPError):
    error_code = "invalid_platform"
    http_status = 400


class PlatformDisabledError(MCPError):
    error_code = "platform_disabled"
    http_status = 400


class AuthError(MCPError):
    error_code = "unauthorized"
    http_status = 401


class PermissionDeniedError(MCPError):
    error_code = "permission_denied"
    http_status = 403


class ResourceNotFoundError(MCPError):
    error_code = "resource_not_found"
    http_status = 404


class RateLimitExceededError(MCPError):
    error_code = "rate_limit_exceeded"
    http_status = 429


class PlatformAPIError(MCPError):
    error_code = "platform_api_error"
    http_status = 502


class SSECapacityExceededError(MCPError):
    error_code = "sse_capacity_exceeded"
    http_status = 503


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(MCPError)
    async def _mcp_error_handler(_req: Request, exc: MCPError) -> JSONResponse:
        return JSONResponse(status_code=exc.http_status, content=exc.to_dict())

    @app.exception_handler(Exception)
    async def _unhandled(_req: Request, exc: Exception) -> JSONResponse:  # noqa: ARG001
        body = {"error": "internal_error", "message": "服务内部错误"}
        if (tid := get_trace_id()):
            body["trace_id"] = tid
        return JSONResponse(status_code=500, content=body)
