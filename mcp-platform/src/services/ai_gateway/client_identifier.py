"""AI 客户端来源识别。"""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Request


@dataclass(slots=True)
class AIClientContext:
    """一次 AI 客户端请求的识别结果。"""

    client_id: str
    client_type: str
    protocol_version: str
    connection_mode: str = "http"
    tool_family: str = "generic_mcp"
    is_ai_client: bool = False


def identify_client(request: Request, payload: dict | None = None) -> AIClientContext:
    """从 Header 和请求体识别 AI 客户端。"""
    payload = payload or {}
    headers = getattr(request, "headers", {}) or {}
    client_info = payload.get("clientInfo") if isinstance(payload.get("clientInfo"), dict) else {}
    header_client_id = headers.get("X-AI-Client-ID")
    header_client_type = headers.get("X-AI-Client-Type")
    protocol_version = headers.get("X-MCP-Version") or payload.get("protocolVersion") or "1.0.0"
    client_id = header_client_id or client_info.get("name") or "unknown_default"
    client_type = header_client_type or client_info.get("type") or "unknown"
    is_ai_client = bool(header_client_id or header_client_type or payload.get("clientInfo"))
    return AIClientContext(
        client_id=client_id,
        client_type=client_type,
        protocol_version=str(protocol_version),
        connection_mode="http",
        tool_family=str(client_info.get("name") or "generic_mcp"),
        is_ai_client=is_ai_client,
    )
