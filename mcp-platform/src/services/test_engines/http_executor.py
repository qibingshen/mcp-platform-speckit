"""测试中心共享 HTTP 执行核心。"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Any

import httpx

SENSITIVE_HEADERS = {"authorization", "cookie", "x-api-key", "token"}


@dataclass(slots=True)
class HTTPExecutionResult:
    ok: bool
    status_code: int | None
    duration_ms: int
    response_summary: dict[str, Any]
    response_bytes: int = 0
    error_message: str | None = None


def redact_headers(headers: dict[str, Any] | None) -> dict[str, Any]:
    safe: dict[str, Any] = {}
    for key, value in (headers or {}).items():
        safe[key] = "***" if key.lower() in SENSITIVE_HEADERS else value
    return safe


class HTTPExecutor:
    async def request(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        json_body: Any = None,
        timeout_seconds: int = 30,
        retry_count: int = 0,
    ) -> HTTPExecutionResult:
        attempts = max(1, retry_count + 1)
        last_error: str | None = None
        started = time.monotonic()
        for attempt in range(attempts):
            try:
                async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                    response = await client.request(method, url, headers=headers, json=json_body)
                duration_ms = int((time.monotonic() - started) * 1000)
                content = response.content or b""
                return HTTPExecutionResult(
                    ok=200 <= response.status_code < 400,
                    status_code=response.status_code,
                    duration_ms=duration_ms,
                    response_summary={
                        "status_code": response.status_code,
                        "headers": redact_headers(dict(response.headers)),
                        "body_preview": content[:500].decode("utf-8", errors="replace"),
                    },
                    response_bytes=len(content),
                    error_message=None if response.is_success else response.text[:500],
                )
            except Exception as exc:  # noqa: BLE001
                last_error = str(exc)
                if attempt < attempts - 1:
                    await asyncio.sleep(0.05 * (attempt + 1))
        return HTTPExecutionResult(
            ok=False,
            status_code=None,
            duration_ms=int((time.monotonic() - started) * 1000),
            response_summary={},
            error_message=last_error,
        )
