"""MCP HTTP 路由（统一 JSON-RPC 风格 + SSE 事件流）。

设计：
- POST /mcp/tools/list — 返回工具清单（schema）
- POST /mcp/tools/call — 调用工具（参数 + 返回值）
- GET  /mcp/events     — SSE 事件流（Token 状态、报告进度、机器人消息）
- 响应统一携带 X-MCP-Version 头
"""

from __future__ import annotations

import asyncio
import json
from contextlib import suppress
from typing import Any

from fastapi import APIRouter, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse, StreamingResponse

from src.container import get_container
from src.core.errors import MCPError, MissingRequiredFieldError
from src.core.logging import get_logger
from src.core.tracing import new_trace_id, set_trace_id
from src.ports import (
    DocumentCreateRequest,
    DocumentEditRequest,
    DocumentInsertTableRequest,
    DocumentMoveRequest,
    DocumentPermissionRequest,
)
from src.router.platform_router import validate_platform_argument
from src.schemas.test import ReportDeliveryRequest, TestControlRequest, TestTaskCreateRequest
from src.storage.conversation_repository import ConversationRepository

logger = get_logger("router.mcp")

router = APIRouter(prefix="/mcp", tags=["mcp"])

MCP_VERSION = "1.0.0"


def _mcp_headers() -> dict[str, str]:
    return {"X-MCP-Version": MCP_VERSION}


# ============= Tool schema =============
TOOLS: list[dict[str, Any]] = [
    {
        "name": "document.create",
        "description": "在指定平台（钉钉/飞书）创建新文档",
        "input_schema": {
            "type": "object",
            "required": ["platform", "corp_id", "title"],
            "properties": {
                "platform": {"type": "string", "enum": ["dingtalk", "feishu"]},
                "corp_id": {"type": "string"},
                "title": {"type": "string"},
                "dir_path": {"type": "string"},
                "initial_content": {"type": "string"},
                "template_id": {"type": "string"},
                "operator_id": {"type": "string"},
            },
        },
    },
    {
        "name": "document.export_task_status",
        "description": "查询批量文档导出任务状态",
        "input_schema": {
            "type": "object",
            "required": ["platform", "task_id"],
            "properties": {
                "platform": {"type": "string", "enum": ["dingtalk", "feishu"]},
                "task_id": {"type": "string"},
            },
        },
    },
    {
        "name": "document.edit",
        "description": "编辑指定文档的块内容",
        "input_schema": {
            "type": "object",
            "required": ["platform", "corp_id", "doc_id", "edits"],
            "properties": {
                "platform": {"type": "string", "enum": ["dingtalk", "feishu"]},
                "corp_id": {"type": "string"},
                "doc_id": {"type": "string"},
                "edits": {"type": "array", "items": {"type": "object"}},
                "operator_id": {"type": "string"},
            },
        },
    },
    {
        "name": "document.insert_table",
        "description": "在文档中插入表格",
        "input_schema": {
            "type": "object",
            "required": ["platform", "corp_id", "doc_id", "rows"],
            "properties": {
                "platform": {"type": "string", "enum": ["dingtalk", "feishu"]},
                "corp_id": {"type": "string"},
                "doc_id": {"type": "string"},
                "columns": {"type": "array", "items": {"type": "string"}},
                "rows": {"type": "array"},
                "insert_at": {"type": "string"},
            },
        },
    },
    {
        "name": "document.set_permission",
        "description": "设置文档成员权限",
        "input_schema": {
            "type": "object",
            "required": ["platform", "corp_id", "doc_id", "member_id"],
            "properties": {
                "platform": {"type": "string", "enum": ["dingtalk", "feishu"]},
                "corp_id": {"type": "string"},
                "doc_id": {"type": "string"},
                "member_id": {"type": "string"},
                "member_type": {"type": "string", "enum": ["user", "department", "all"]},
                "role": {"type": "string", "enum": ["reader", "editor", "owner"]},
            },
        },
    },
    {
        "name": "document.move",
        "description": "把文档移动到指定目录",
        "input_schema": {
            "type": "object",
            "required": ["platform", "corp_id", "doc_id", "target_dir_path"],
            "properties": {
                "platform": {"type": "string"},
                "corp_id": {"type": "string"},
                "doc_id": {"type": "string"},
                "target_dir_path": {"type": "string"},
            },
        },
    },
    {
        "name": "document.export",
        "description": "导出单个文档为 pdf/word/markdown",
        "input_schema": {
            "type": "object",
            "required": ["platform", "corp_id", "doc_id"],
            "properties": {
                "platform": {"type": "string"},
                "corp_id": {"type": "string"},
                "doc_id": {"type": "string"},
                "format": {"type": "string", "enum": ["pdf", "word", "markdown"]},
            },
        },
    },
    {
        "name": "report.generate",
        "description": "异步生成报告（基于模板 + 数据源）",
        "input_schema": {
            "type": "object",
            "required": ["platform", "corp_id", "template_id", "report_title"],
            "properties": {
                "platform": {"type": "string"},
                "corp_id": {"type": "string"},
                "template_id": {"type": "string"},
                "data_source_type": {"type": "string", "enum": ["manual", "http_json"], "default": "manual"},
                "data_source_config": {"type": "object"},
                "target_dir_path": {"type": "string"},
                "report_title": {"type": "string"},
            },
        },
    },
    {
        "name": "report.get_task",
        "description": "查询报告任务状态",
        "input_schema": {
            "type": "object",
            "required": ["platform", "task_id"],
            "properties": {
                "platform": {"type": "string", "enum": ["dingtalk", "feishu"]},
                "task_id": {"type": "string"},
            },
        },
    },
    {
        "name": "robot.send",
        "description": "通过平台机器人发送消息",
        "input_schema": {
            "type": "object",
            "required": ["platform", "corp_id", "group_id", "content"],
            "properties": {
                "platform": {"type": "string"},
                "corp_id": {"type": "string"},
                "group_id": {"type": "string"},
                "content": {"type": "string"},
                "message_type": {"type": "string", "enum": ["text", "markdown", "card"]},
                "speech_channel": {"type": "string", "enum": ["internal", "external"]},
            },
        },
    },
    {
        "name": "robot.broadcast",
        "description": "通过平台机器人向多个群发送同一消息",
        "input_schema": {
            "type": "object",
            "required": ["platform", "corp_id", "group_ids", "content"],
            "properties": {
                "platform": {"type": "string"},
                "corp_id": {"type": "string"},
                "group_ids": {"type": "array", "items": {"type": "string"}},
                "content": {"type": "string"},
                "message_type": {"type": "string", "enum": ["text", "markdown", "card"]},
                "speech_channel": {"type": "string", "enum": ["internal", "external"]},
            },
        },
    },
    {
        "name": "robot.query_history",
        "description": "查询机器人会话历史",
        "input_schema": {
            "type": "object",
            "required": ["platform", "corp_id"],
            "properties": {
                "platform": {"type": "string", "enum": ["dingtalk", "feishu"]},
                "corp_id": {"type": "string"},
                "group_id": {"type": "string"},
                "user_id": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 200},
            },
        },
    },
    {
        "name": "test.run",
        "description": "创建并执行智能测试任务（Swagger 接口、性能、页面自动化）",
        "input_schema": {
            "type": "object",
            "required": ["test_types"],
            "properties": {
                "test_types": {"type": "array", "items": {"type": "string", "enum": ["swagger", "performance", "ui"]}},
                "target_url": {"type": "string"},
                "swagger_file": {"type": "string"},
                "environment": {"type": "string"},
                "concurrency": {"type": "integer", "minimum": 1},
                "timeout_seconds": {"type": "integer", "minimum": 1},
                "retry_count": {"type": "integer", "minimum": 0},
                "duration_seconds": {"type": "integer", "minimum": 1},
                "request_total": {"type": "integer", "minimum": 1},
                "max_rate_per_second": {"type": "integer", "minimum": 1},
                "requirement": {"type": "string"},
                "llm": {"type": "object"},
                "push": {"type": "object"},
                "document": {"type": "object"},
                "report_mode": {"type": "string", "enum": ["brief", "full", "custom"]},
                "risk_policy": {"type": "string", "enum": ["skip_dangerous", "confirm_required", "allow_explicit"]},
            },
        },
    },
    {
        "name": "test.get_task",
        "description": "查询智能测试任务状态和详情",
        "input_schema": {"type": "object", "required": ["task_id"], "properties": {"task_id": {"type": "string"}}},
    },
    {
        "name": "test.control",
        "description": "暂停、终止或重测智能测试任务",
        "input_schema": {
            "type": "object",
            "required": ["task_id", "action"],
            "properties": {
                "task_id": {"type": "string"},
                "action": {"type": "string", "enum": ["pause", "terminate", "retry"]},
                "reason": {"type": "string"},
            },
        },
    },
    {
        "name": "test.list_reports",
        "description": "查询智能测试历史报告",
        "input_schema": {
            "type": "object",
            "required": [],
            "properties": {"task_id": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 200}},
        },
    },
    {
        "name": "test.deliver_report",
        "description": "将智能测试报告推送到钉钉/飞书或保存为云文档",
        "input_schema": {
            "type": "object",
            "required": ["report_id", "delivery_type", "platform", "target"],
            "properties": {
                "report_id": {"type": "string"},
                "delivery_type": {"type": "string", "enum": ["robot_group", "online_document", "export_file"]},
                "platform": {"type": "string", "enum": ["dingtalk", "feishu"]},
                "corp_id": {"type": "string"},
                "target": {"type": "string"},
            },
        },
    },
]


@router.post("/tools/list")
async def list_tools() -> Response:
    body = json.dumps({"tools": TOOLS}, ensure_ascii=False)
    return Response(content=body, media_type="application/json", headers=_mcp_headers())


def _require(args: dict, *keys: str) -> None:
    missing = [k for k in keys if not args.get(k)]
    if missing:
        raise MissingRequiredFieldError(f"缺少必填参数：{', '.join(missing)}", payload={"field": missing[0]})


async def _dispatch(name: str, args: dict[str, Any]) -> Any:
    c = get_container()
    if name == "document.create":
        _require(args, "platform", "corp_id", "title")
        validate_platform_argument(args)
        info = await c.documents.create(DocumentCreateRequest(**args))
        return info.model_dump()
    if name == "document.edit":
        _require(args, "platform", "corp_id", "doc_id", "edits")
        validate_platform_argument(args)
        info = await c.documents.edit(DocumentEditRequest(**args))
        return info.model_dump()
    if name == "document.insert_table":
        _require(args, "platform", "corp_id", "doc_id", "rows")
        validate_platform_argument(args)
        info = await c.documents.insert_table(DocumentInsertTableRequest(**args))
        return info.model_dump()
    if name == "document.set_permission":
        _require(args, "platform", "corp_id", "doc_id", "member_id")
        validate_platform_argument(args)
        await c.documents.set_permission(DocumentPermissionRequest(**args))
        return {"ok": True}
    if name == "document.move":
        _require(args, "platform", "corp_id", "doc_id", "target_dir_path")
        validate_platform_argument(args)
        info = await c.documents.move(DocumentMoveRequest(**args))
        return info.model_dump()
    if name == "document.export":
        _require(args, "platform", "corp_id", "doc_id")
        validate_platform_argument(args)
        res = await c.documents.export(
            platform=args["platform"],
            corp_id=args["corp_id"],
            doc_id=args["doc_id"],
            format=args.get("format", "pdf"),
        )
        return res.model_dump()
    if name == "document.export_task_status":
        _require(args, "platform", "task_id")
        validate_platform_argument(args)
        from src.storage.task_repository import TaskRepository

        task = await TaskRepository.get(args["task_id"])
        if task is None:
            return {"task_id": args["task_id"], "status": "not_found"}
        return {
            "task_id": task.task_id,
            "status": task.status,
            "progress": 100 if task.status == "completed" else 0,
            "output_url": task.output_doc_url,
            "failure_reason": task.error_message,
        }
    if name == "report.generate":
        _require(args, "platform", "corp_id", "template_id", "report_title")
        validate_platform_argument(args)
        task_id = await c.reports.create_task(
            platform=args["platform"],
            corp_id=args["corp_id"],
            template_id=args["template_id"],
            data_source_type=args.get("data_source_type", "manual"),
            data_source_config=args.get("data_source_config", {}),
            target_dir_path=args.get("target_dir_path", "/mcp-archive"),
            report_title=args["report_title"],
            triggered_by=args.get("operator_id", "mcp:unknown"),
        )
        return {"task_id": task_id, "status": "pending"}
    if name == "report.get_task":
        _require(args, "platform", "task_id")
        validate_platform_argument(args)
        task = await c.reports.get_status(args["task_id"])
        if task is None:
            return {"task_id": args["task_id"], "status": "not_found"}
        return {
            "task_id": task.task_id,
            "status": task.status,
            "doc_id": task.output_doc_id,
            "doc_url": task.output_doc_url,
            "error_code": task.error_code,
            "error_message": task.error_message,
        }
    if name == "robot.send":
        _require(args, "platform", "corp_id", "group_id", "content")
        from src.ports.models import RobotMessageOutbound

        validate_platform_argument(args)
        bundle = c.registry.get(args["platform"])
        msg_id = await bundle.robot.send_message(RobotMessageOutbound(**args))
        return {"message_id": msg_id}
    if name == "robot.broadcast":
        _require(args, "platform", "corp_id", "group_ids", "content")
        from src.ports.models import RobotMessageOutbound

        validate_platform_argument(args)
        bundle = c.registry.get(args["platform"])
        message_ids = []
        for group_id in args["group_ids"]:
            msg_id = await bundle.robot.send_message(
                RobotMessageOutbound(
                    platform=args["platform"],
                    corp_id=args["corp_id"],
                    group_id=group_id,
                    content=args["content"],
                    message_type=args.get("message_type", "text"),
                    speech_channel=args.get("speech_channel", "internal"),
                    extra=args.get("extra", {}),
                )
            )
            message_ids.append({"group_id": group_id, "message_id": msg_id})
        return {"messages": message_ids}
    if name == "robot.query_history":
        _require(args, "platform", "corp_id")
        validate_platform_argument(args)
        rows = await ConversationRepository.query_history(
            platform=args["platform"],
            corp_id=args["corp_id"],
            group_id=args.get("group_id"),
            user_id=args.get("user_id"),
            limit=int(args.get("limit", 50)),
        )
        return {
            "items": [
                {
                    "message_id": row.message_id,
                    "session_id": row.session_id,
                    "group_id": row.group_id,
                    "sender_id": row.sender_id,
                    "content": row.content,
                    "direction": row.direction,
                    "matched_command": row.matched_command,
                    "timestamp": row.timestamp.isoformat() if row.timestamp else None,
                }
                for row in rows
            ]
        }
    if name == "test.run":
        request = TestTaskCreateRequest(**args)
        return await c.tests.run(request, trigger_source="mcp")
    if name == "test.get_task":
        _require(args, "task_id")
        task = await c.tests.get_task(args["task_id"])
        return task or {"task_id": args["task_id"], "status": "not_found"}
    if name == "test.control":
        _require(args, "task_id", "action")
        return await c.tests.control(
            args["task_id"], TestControlRequest(action=args["action"], reason=args.get("reason"))
        )
    if name == "test.list_reports":
        return {"items": await c.tests.list_reports(task_id=args.get("task_id"), limit=int(args.get("limit", 20)))}
    if name == "test.deliver_report":
        _require(args, "report_id", "delivery_type", "platform", "target")
        request = ReportDeliveryRequest(**{key: value for key, value in args.items() if key != "report_id"})
        return await c.tests.deliver_report(args["report_id"], request)
    raise MCPError(f"未知 Tool：{name}", error_code="tool_not_found", http_status=404)


@router.post("/tools/call")
async def call_tool(request: Request) -> Response:
    payload = await request.json()
    name = payload.get("name")
    args = payload.get("arguments", {}) or {}
    set_trace_id(new_trace_id())
    if not name:
        raise MissingRequiredFieldError("缺少 name 字段", payload={"field": "name"})
    result = await _dispatch(name, args)
    body = json.dumps(jsonable_encoder({"name": name, "result": result}), ensure_ascii=False)
    return Response(content=body, media_type="application/json", headers=_mcp_headers())


# ============= SSE =============
@router.get("/events")
async def events(request: Request) -> StreamingResponse:
    container = get_container()
    if len(container.sse_subscribers) >= container.config.global_settings.sse_max_connections:
        return JSONResponse(
            status_code=503,
            content={
                "error": "sse_capacity_exceeded",
                "limit": container.config.global_settings.sse_max_connections,
            },
            headers={"Retry-After": "30", **_mcp_headers()},
        )
    queue: asyncio.Queue[str] = asyncio.Queue(maxsize=256)
    container.sse_subscribers.append(queue)

    async def gen():
        try:
            yield f"event: ready\ndata: {json.dumps({'version': MCP_VERSION})}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield item
                except TimeoutError:
                    yield "event: ping\ndata: {}\n\n"
        finally:
            if queue in container.sse_subscribers:
                container.sse_subscribers.remove(queue)

    return StreamingResponse(gen(), media_type="text/event-stream", headers=_mcp_headers())


async def broadcast_sse(event: str, data: dict[str, Any]) -> None:
    c = get_container()
    payload = f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
    for q in list(c.sse_subscribers):
        with suppress(asyncio.QueueFull):
            q.put_nowait(payload)
