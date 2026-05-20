"""http_json 数据源（FR-B005）：httpx 异步 GET → JSON。"""
from __future__ import annotations

from typing import Any

import httpx

from src.core.errors import MCPError


async def load_http_json(config: dict[str, Any]) -> dict[str, Any]:
    url = config.get("url")
    if not url:
        raise MCPError("http_json 数据源必须提供 url", payload={"field": "url"})
    headers = config.get("headers") or {}
    method = config.get("method", "GET").upper()
    timeout = float(config.get("timeout_sec", 10.0))
    auth = None
    if (basic := config.get("basic_auth")):
        auth = (basic.get("username", ""), basic.get("password", ""))
    elif (bearer := config.get("bearer_token")):
        headers["Authorization"] = f"Bearer {bearer}"

    async with httpx.AsyncClient(timeout=timeout) as client:
        try:
            resp = await client.request(method, url, headers=headers, auth=auth,
                                        json=config.get("body"))
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            raise MCPError(f"数据源不可达：{exc}", payload={"url": url}) from exc
        return resp.json()
