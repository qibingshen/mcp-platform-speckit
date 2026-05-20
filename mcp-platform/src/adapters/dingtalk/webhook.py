"""钉钉 Webhook 事件校验与标准化。"""
from __future__ import annotations

import base64
import hashlib
import hmac
import time
from typing import Any
from urllib.parse import quote_plus

from src.core.errors import MCPError

_PROCESSED_EVENT_IDS: set[str] = set()


def verify_dingtalk_signature(*, secret: str | None, timestamp: str | None, sign: str | None) -> None:
    if not secret:
        return
    if not timestamp or not sign:
        raise MCPError("DingTalk webhook 签名缺失", error_code="invalid_signature", http_status=400)
    try:
        ts = int(timestamp)
    except ValueError as exc:
        raise MCPError("DingTalk webhook timestamp 非法", error_code="invalid_signature", http_status=400) from exc
    if abs(int(time.time() * 1000) - ts) > 10 * 60 * 1000:
        raise MCPError("DingTalk webhook timestamp 过期", error_code="invalid_signature", http_status=400)
    string_to_sign = f"{timestamp}\n{secret}"
    expected = quote_plus(
        base64.b64encode(hmac.new(secret.encode(), string_to_sign.encode(), hashlib.sha256).digest()).decode()
    )
    if not hmac.compare_digest(expected, sign):
        raise MCPError("DingTalk webhook 签名校验失败", error_code="invalid_signature", http_status=400)


def normalize_dingtalk_doc_event(payload: dict[str, Any]) -> dict[str, Any]:
    event_id = str(payload.get("event_id") or payload.get("eventId") or payload.get("id") or "")
    doc_id = str(payload.get("doc_id") or payload.get("docId") or payload.get("resourceId") or "")
    change_type = str(payload.get("change_type") or payload.get("changeType") or payload.get("eventType") or "unknown")
    timestamp = payload.get("timestamp") or payload.get("eventTime") or int(time.time() * 1000)
    return {"event_id": event_id, "doc_id": doc_id, "change_type": change_type, "timestamp": timestamp}


def mark_processed(event_id: str) -> bool:
    if not event_id:
        return False
    if event_id in _PROCESSED_EVENT_IDS:
        return True
    _PROCESSED_EVENT_IDS.add(event_id)
    return False