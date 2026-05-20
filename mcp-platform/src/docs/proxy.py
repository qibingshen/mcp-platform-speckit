from __future__ import annotations

from typing import Any

import httpx
from fastapi import Request

from src.core.errors import MCPError, MissingRequiredFieldError


async def proxy_try_it_out(
    request: Request,
    payload: dict[str, Any],
    *,
    core_app: Any | None = None,
    core_mcp_base_url: str = "http://127.0.0.1:3000",
) -> dict[str, Any]:
    name = payload.get("name")
    if not name:
        raise MissingRequiredFieldError("缺少 name 字段", payload={"field": "name"})

    body = {"name": name, "arguments": payload.get("arguments", {}) or {}}
    headers = {
        key: value
        for key, value in request.headers.items()
        if key.lower() in {"authorization", "x-api-key", "x-mcp-version", "x-trace-id"}
    }

    if core_app is not None:
        transport = httpx.ASGITransport(app=core_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://core-mcp") as client:
            response = await client.post("/mcp/tools/call", json=body, headers=headers)
    else:
        async with httpx.AsyncClient(base_url=core_mcp_base_url, timeout=30.0) as client:
            response = await client.post("/mcp/tools/call", json=body, headers=headers)

    if response.status_code >= 400:
        try:
            error_payload = response.json()
        except ValueError:
            error_payload = {"message": response.text}
        raise MCPError(
            error_payload.get("message", "MCP tool call failed"),
            payload={key: value for key, value in error_payload.items() if key not in {"error", "message"}},
            error_code=error_payload.get("error", "platform_api_error"),
            http_status=response.status_code,
        )
    return response.json()