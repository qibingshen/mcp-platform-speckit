"""MCP 文档操作示例：create → edit → permission → export。

运行前：
  python examples/doc_operations.py --base-url http://127.0.0.1:3000
"""
from __future__ import annotations

import argparse
import asyncio
from typing import Any

import httpx


async def call_tool(client: httpx.AsyncClient, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    resp = await client.post("/mcp/tools/call", json={"name": name, "arguments": arguments})
    resp.raise_for_status()
    return resp.json()["result"]


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:3000")
    parser.add_argument("--platform", default="dingtalk", choices=["dingtalk", "feishu"])
    parser.add_argument("--corp-id", default="demo-corp")
    args = parser.parse_args()

    async with httpx.AsyncClient(base_url=args.base_url, timeout=30.0) as client:
        doc = await call_tool(client, "document.create", {
            "platform": args.platform,
            "corp_id": args.corp_id,
            "title": "MCP 示例文档",
            "dir_path": "/",
            "initial_content": "由 MCP 服务创建。",
        })
        print("created:", doc)
        doc_id = doc["doc_id"]

        edited = await call_tool(client, "document.edit", {
            "platform": args.platform,
            "corp_id": args.corp_id,
            "doc_id": doc_id,
            "edits": [{"op": "append", "text": "\n追加一段内容。"}],
        })
        print("edited:", edited)

        await call_tool(client, "document.set_permission", {
            "platform": args.platform,
            "corp_id": args.corp_id,
            "doc_id": doc_id,
            "member_id": "user-demo",
            "member_type": "user",
            "role": "read",
        })
        print("permission set")

        exported = await call_tool(client, "document.export", {
            "platform": args.platform,
            "corp_id": args.corp_id,
            "doc_id": doc_id,
            "format": "pdf",
        })
        print("exported:", exported)


if __name__ == "__main__":
    asyncio.run(main())
