"""CLI 到主服务和 Swagger 文档服务的 HTTP 客户端。"""
from __future__ import annotations

from typing import Any

import httpx

from src.cli.context import CLIExecutionContext
from src.cli.errors import EXIT_PERMISSION, EXIT_PLATFORM, EXIT_SERVICE_UNAVAILABLE, CLIError


class CLIClient:
    def __init__(self, context: CLIExecutionContext, *, timeout: float = 10.0) -> None:
        self.context = context
        self.timeout = timeout

    def get(self, path: str, *, docs: bool = False) -> dict[str, Any]:
        base = self.context.target.docs_base_url if docs else self.context.target.base_url
        url = f"{base.rstrip('/')}/{path.lstrip('/')}"
        try:
            response = httpx.get(url, headers=self.context.auth_headers, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as exc:
            raise self._http_error(exc) from exc
        except httpx.HTTPError as exc:
            raise CLIError(
                code="service_unavailable",
                message=f"无法连接目标服务：{url}",
                exit_code=EXIT_SERVICE_UNAVAILABLE,
                category="network",
                retryable=True,
                next_steps=["检查服务是否启动", "检查 --base-url 或 --docs-base-url 是否正确"],
            ) from exc

    def post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.context.target.base_url.rstrip('/')}/{path.lstrip('/')}"
        try:
            response = httpx.post(url, json=payload, headers=self.context.auth_headers, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as exc:
            raise self._http_error(exc) from exc
        except httpx.HTTPError as exc:
            raise CLIError(
                code="service_unavailable",
                message=f"无法连接目标服务：{url}",
                exit_code=EXIT_SERVICE_UNAVAILABLE,
                category="network",
                retryable=True,
                next_steps=["检查服务是否启动", "检查 --base-url 是否正确"],
            ) from exc

    def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        payload = self.post("/mcp/tools/call", {"name": name, "arguments": arguments})
        return payload.get("result", payload)

    @staticmethod
    def _http_error(exc: httpx.HTTPStatusError) -> CLIError:
        status = exc.response.status_code
        try:
            body = exc.response.json()
        except ValueError:
            body = {"message": exc.response.text}
        code = body.get("error") or body.get("detail") or "http_error"
        message = body.get("message") or str(code)
        if status in {401, 403}:
            exit_code = EXIT_PERMISSION
            category = "permission"
        else:
            exit_code = EXIT_PLATFORM if status >= 500 else EXIT_SERVICE_UNAVAILABLE
            category = "http"
        return CLIError(
            code=str(code),
            message=message,
            exit_code=exit_code,
            category=category,
            retryable=status >= 500,
            details={"status_code": status},
            next_steps=["查看服务日志和 trace 标识定位失败原因"],
        )
