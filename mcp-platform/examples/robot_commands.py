"""MCP 机器人消息发送示例。

运行前：
  python examples/robot_commands.py --base-url http://127.0.0.1:3000 --group-id demo-group
"""
from __future__ import annotations

import argparse
import asyncio

import httpx


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:3000")
    parser.add_argument("--platform", default="dingtalk", choices=["dingtalk", "feishu"])
    parser.add_argument("--corp-id", default="demo-corp")
    parser.add_argument("--group-id", required=True)
    args = parser.parse_args()

    async with httpx.AsyncClient(base_url=args.base_url, timeout=30.0) as client:
        resp = await client.post("/mcp/tools/call", json={
            "name": "robot.send",
            "arguments": {
                "platform": args.platform,
                "corp_id": args.corp_id,
                "group_id": args.group_id,
                "content": "这是一条来自 MCP 服务的测试消息。",
                "message_type": "text",
                "speech_channel": "internal",
            },
        })
        resp.raise_for_status()
        print(resp.json())


if __name__ == "__main__":
    asyncio.run(main())
