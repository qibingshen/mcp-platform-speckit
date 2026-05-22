"""AI 网关测试夹具。"""

from __future__ import annotations

import pytest


@pytest.fixture()
def ai_client_headers() -> dict[str, str]:
    return {
        "X-AI-Client-ID": "generic_mcp_ide",
        "X-AI-Client-Type": "ide_assistant",
        "X-MCP-Version": "1.0.0",
    }


@pytest.fixture()
def ai_tool_call_payload() -> dict:
    return {"name": "test.get_task", "arguments": {"task_id": "not-exists"}}
