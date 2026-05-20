"""报告 MCP Tool 目录。"""
from __future__ import annotations

from src.router.mcp_router import TOOLS

REPORT_TOOLS = [tool for tool in TOOLS if tool["name"].startswith("report.")]

__all__ = ["REPORT_TOOLS"]