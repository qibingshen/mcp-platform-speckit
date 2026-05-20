from __future__ import annotations

TOOL_GROUPS = {
    "document": "Document operations",
    "report": "Report generation",
    "robot": "Robot messaging",
    "mcp": "MCP protocol",
}


def tag_for_tool(tool_name: str) -> str:
    return tool_name.split(".", 1)[0] if "." in tool_name else "mcp"