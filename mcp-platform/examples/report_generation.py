"""MCP 报告生成示例：manual/http/local_file 数据源 + task 轮询。

运行前：
  python examples/report_generation.py --base-url http://127.0.0.1:3000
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
        created = await call_tool(client, "report.generate", {
            "platform": args.platform,
            "corp_id": args.corp_id,
            "template_id": "daily_report",
            "data_source_type": "manual",
            "data_source_config": {
                "data": {
                    "date": "2026-05-19",
                    "items": ["完成双平台抽象", "完成 MCP 路由", "补齐启动文档"],
                    "risks": ["真实企业凭证需上线前验证"],
                }
            },
            "target_dir_path": "/reports",
            "report_title": "MCP 示例日报",
            "triggered_by": "examples/report_generation.py",
        })
        task_id = created["task_id"]
        print("task_id:", task_id)

        for _ in range(20):
            status = await call_tool(client, "report.get_task", {"platform": args.platform, "task_id": task_id})
            print("status:", status)
            if status.get("status") in {"completed", "failed"}:
                break
            await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(main())
