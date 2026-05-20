from __future__ import annotations

from copy import deepcopy
from typing import Any

from src.core.errors import global_error_codes
from src.docs.metadata import TOOL_GROUPS, tag_for_tool
from src.router.mcp_router import TOOLS


def _error_response_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "required": ["error", "message"],
        "properties": {
            "error": {"type": "string", "enum": [item["code"] for item in global_error_codes()]},
            "message": {"type": "string"},
            "trace_id": {"type": "string"},
            "field": {"type": "string"},
        },
    }


def _success_response_schema(tool_name: str) -> dict[str, Any]:
    return {
        "type": "object",
        "required": ["name", "result"],
        "properties": {
            "name": {"type": "string", "const": tool_name},
            "result": {"type": "object"},
        },
    }


def _error_response(description: str) -> dict[str, Any]:
    return {
        "description": description,
        "content": {
            "application/json": {
                "schema": {"$ref": "#/components/schemas/ErrorResponse"},
            },
        },
    }


def _operation_for_tool(tool: dict[str, Any]) -> dict[str, Any]:
    tool_name = tool["name"]
    request_schema = deepcopy(tool["input_schema"])
    return {
        "tags": [tag_for_tool(tool_name)],
        "operationId": tool_name.replace(".", "_"),
        "summary": tool["description"],
        "description": "Executes this capability through the standard MCP /mcp/tools/call flow.",
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {
                    "schema": request_schema,
                    "example": {"platform": "dingtalk"},
                }
            },
        },
        "responses": {
            "200": {
                "description": "Standard MCP tool call result.",
                "content": {"application/json": {"schema": _success_response_schema(tool_name)}},
            },
            "400": _error_response("Validation error"),
            "401": _error_response("Authentication error"),
            "403": _error_response("Permission error"),
            "429": _error_response("Rate limit exceeded"),
            "500": _error_response("Internal error"),
        },
        "x-mcp-tool-name": tool_name,
    }


def build_openapi_document() -> dict[str, Any]:
    paths = {
        f"/mcp/tools/{tool['name']}": {"post": _operation_for_tool(tool)}
        for tool in TOOLS
    }
    return {
        "openapi": "3.1.0",
        "info": {
            "title": "MCP DingTalk/Feishu Platform API",
            "version": "1.0.0",
            "description": "Swagger documentation generated from runtime MCP Tool definitions.",
        },
        "tags": [{"name": name, "description": desc} for name, desc in TOOL_GROUPS.items()],
        "paths": paths,
        "components": {
            "schemas": {
                "ErrorResponse": _error_response_schema(),
            },
            "securitySchemes": {
                "ApiKeyAuth": {"type": "apiKey", "in": "header", "name": "X-API-Key"},
                "BearerAuth": {"type": "http", "scheme": "bearer"},
            },
        },
    }