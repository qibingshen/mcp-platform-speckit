"""文档 Tool Schema 契约测试。"""
from __future__ import annotations

from src.router.mcp_router import TOOLS


def _tool(name: str) -> dict:
    return next(tool for tool in TOOLS if tool["name"] == name)


def test_document_tools_require_platform_and_corp_id():
    for name in [
        "document.create",
        "document.edit",
        "document.insert_table",
        "document.set_permission",
        "document.move",
        "document.export",
    ]:
        required = set(_tool(name)["input_schema"]["required"])
        assert "platform" in required
        assert "corp_id" in required