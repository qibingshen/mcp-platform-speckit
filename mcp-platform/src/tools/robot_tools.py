"""机器人 MCP Tool 目录。"""
from __future__ import annotations

from src.router.mcp_router import TOOLS

ROBOT_TOOLS = [tool for tool in TOOLS if tool["name"].startswith("robot.")]

__all__ = ["ROBOT_TOOLS"]