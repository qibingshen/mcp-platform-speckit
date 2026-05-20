"""文档 MCP Tool 目录。"""
from __future__ import annotations

from src.router.mcp_router import TOOLS

DOC_TOOLS = [tool for tool in TOOLS if tool["name"].startswith("document.")]

__all__ = ["DOC_TOOLS"]