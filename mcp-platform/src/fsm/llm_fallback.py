"""可选 LLM 兜底。

外部群始终禁用；LLM 不可达时返回 None，由上层回复未识别指令。
"""
from __future__ import annotations

import httpx


async def try_llm_fallback(
    *,
    enabled: bool,
    api_url: str,
    api_key: str | None,
    text: str,
    is_external_group: bool,
) -> str | None:
    if not enabled or is_external_group or not api_url:
        return None
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(api_url, json={"text": text}, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            return data.get("intent") or data.get("reply")
    except httpx.HTTPError:
        return None
