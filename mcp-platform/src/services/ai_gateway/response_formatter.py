"""AI 网关响应格式化。"""

from __future__ import annotations

from typing import Any

from fastapi.encoders import jsonable_encoder


def format_ai_response(
    *,
    name: str,
    result: Any,
    trace_id: str | None,
    client_id: str,
    client_type: str,
    wrapper: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """按适配规则封装 AI 客户端响应。"""
    wrapper = wrapper or {}
    encoded_result = jsonable_encoder(result)
    result_path = wrapper.get("result_path") or "$.result"
    result_key = "data" if result_path == "$.data" else "result"
    payload: dict[str, Any] = {
        "name": name,
        result_key: encoded_result,
        "client": {"clientId": client_id, "clientType": client_type},
    }
    if wrapper.get("include_trace_id", True):
        payload["traceId"] = trace_id
    return payload
