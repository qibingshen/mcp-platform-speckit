"""飞书 Webhook 事件校验、解密与标准化。"""
from __future__ import annotations

import base64
import hashlib
import json
import time
from typing import Any

from Crypto.Cipher import AES

from src.core.errors import MCPError

_PROCESSED_EVENT_IDS: set[str] = set()


def verify_feishu_token(*, expected: str | None, token: str | None) -> None:
    if expected and token != expected:
        raise MCPError("Feishu webhook verification_token 校验失败", error_code="invalid_signature", http_status=400)


def decrypt_feishu_payload(*, encrypt_key: str | None, encrypted: str | None) -> dict[str, Any] | None:
    if not encrypted:
        return None
    if not encrypt_key:
        raise MCPError("Feishu webhook 已加密但未配置 encrypt_key", error_code="invalid_signature", http_status=400)
    raw = base64.b64decode(encrypted)
    key = hashlib.sha256(encrypt_key.encode()).digest()
    iv, ciphertext = raw[:16], raw[16:]
    cipher = AES.new(key, AES.MODE_CBC, iv)
    plain = cipher.decrypt(ciphertext)
    padding = plain[-1]
    if padding < 1 or padding > 16:
        raise MCPError("Feishu webhook 解密 padding 非法", error_code="invalid_signature", http_status=400)
    return json.loads(plain[:-padding].decode("utf-8"))


def normalize_feishu_doc_event(payload: dict[str, Any]) -> dict[str, Any]:
    header = payload.get("header") or {}
    event = payload.get("event") or {}
    event_id = str(header.get("event_id") or payload.get("uuid") or event.get("event_id") or "")
    doc_id = str(event.get("doc_id") or event.get("file_token") or event.get("obj_token") or "")
    change_type = str(header.get("event_type") or event.get("type") or "unknown")
    timestamp = header.get("create_time") or event.get("timestamp") or int(time.time() * 1000)
    return {"event_id": event_id, "doc_id": doc_id, "change_type": change_type, "timestamp": timestamp}


def mark_processed(event_id: str) -> bool:
    if not event_id:
        return False
    if event_id in _PROCESSED_EVENT_IDS:
        return True
    _PROCESSED_EVENT_IDS.add(event_id)
    return False