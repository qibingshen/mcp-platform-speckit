"""平台 webhook 路由（钉钉 / 飞书 入站消息）。

- /webhook/dingtalk/{corp_id}：钉钉机器人 webhook（含签名校验骨架）
- /webhook/feishu/{app_id}：飞书事件订阅（含 url_verification challenge）
"""
from __future__ import annotations

from fastapi import APIRouter, Request

from src.adapters.dingtalk.webhook import (
    mark_processed as mark_dingtalk_processed,
)
from src.adapters.dingtalk.webhook import (
    normalize_dingtalk_doc_event,
    verify_dingtalk_signature,
)
from src.adapters.feishu.webhook import (
    decrypt_feishu_payload,
    normalize_feishu_doc_event,
    verify_feishu_token,
)
from src.adapters.feishu.webhook import (
    mark_processed as mark_feishu_processed,
)
from src.container import get_container
from src.core.logging import get_logger
from src.router.mcp_router import broadcast_sse
from src.storage.audit_repository import AuditRepository

logger = get_logger("router.webhook")

router = APIRouter(prefix="/webhook", tags=["webhook"])


@router.post("/dingtalk/{corp_id}")
async def dingtalk_webhook(corp_id: str, request: Request) -> dict:
    body = await request.json()
    c = get_container()
    bundle = c.registry.get("dingtalk")
    # 入站消息转译并交给 RobotService
    adapter = bundle.robot  # type: ignore[assignment]
    is_external = bool(body.get("isInAtList", False)) and bool(body.get("conversationType", "1") != "1")
    await adapter.handle_inbound_raw(body, corp_id=corp_id, is_external_group=is_external)  # type: ignore[attr-defined]
    return {"ok": True}


@router.post("/dingtalk/events/{corp_id}")
async def dingtalk_doc_event(corp_id: str, request: Request) -> dict:
    body = await request.json()
    config = get_container().config.dingtalk_by_corp(corp_id)
    secret = config.robot_webhook_token.get_secret_value() if config and config.robot_webhook_token else None
    verify_dingtalk_signature(
        secret=secret,
        timestamp=request.headers.get("timestamp") or request.headers.get("x-dingtalk-timestamp"),
        sign=request.headers.get("sign") or request.headers.get("x-dingtalk-signature"),
    )
    event = normalize_dingtalk_doc_event(body)
    if mark_dingtalk_processed(event["event_id"]):
        return {"ok": True, "duplicate": True}
    await AuditRepository.append(
        module="webhook",
        platform="dingtalk",
        corp_id=corp_id,
        operation_type="doc_event",
        target_id=event.get("doc_id"),
        payload=event,
    )
    await broadcast_sse("document.changed", event)
    return {"ok": True, "event": event}


@router.post("/feishu/{app_id}")
async def feishu_webhook(app_id: str, request: Request) -> dict:
    body = await request.json()
    # 飞书 url_verification challenge
    if body.get("type") == "url_verification":
        return {"challenge": body.get("challenge")}
    c = get_container()
    bundle = c.registry.get("feishu")
    adapter = bundle.robot
    is_external = bool(body.get("event", {}).get("chat_type") == "external")
    await adapter.handle_inbound_raw(body, app_id=app_id, is_external_group=is_external)  # type: ignore[attr-defined]
    return {"ok": True}


@router.post("/feishu/events/{app_id}")
async def feishu_doc_event(app_id: str, request: Request) -> dict:
    body = await request.json()
    if body.get("type") == "url_verification":
        return {"challenge": body.get("challenge")}
    config = get_container().config.feishu_by_app(app_id)
    expected = config.feishu_verification_token.get_secret_value() if config else None
    encrypt_key = config.feishu_encrypt_key.get_secret_value() if config and config.feishu_encrypt_key else None
    decrypted = decrypt_feishu_payload(encrypt_key=encrypt_key, encrypted=body.get("encrypt"))
    payload = decrypted or body
    verify_feishu_token(expected=expected, token=payload.get("token"))
    event = normalize_feishu_doc_event(payload)
    if mark_feishu_processed(event["event_id"]):
        return {"ok": True, "duplicate": True}
    await AuditRepository.append(
        module="webhook",
        platform="feishu",
        corp_id=app_id,
        operation_type="doc_event",
        target_id=event.get("doc_id"),
        payload=event,
    )
    await broadcast_sse("document.changed", event)
    return {"ok": True, "event": event}
