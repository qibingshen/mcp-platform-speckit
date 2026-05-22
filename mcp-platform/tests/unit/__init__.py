"""Webhook 校验与事件标准化测试。"""
from __future__ import annotations

import base64
import hashlib
import hmac
import time
from urllib.parse import quote_plus

import pytest

from src.adapters.dingtalk.webhook import (
    mark_processed as mark_dingtalk_processed,
)
from src.adapters.dingtalk.webhook import (
    normalize_dingtalk_doc_event,
    verify_dingtalk_signature,
)
from src.adapters.feishu.webhook import mark_processed as mark_feishu_processed
from src.adapters.feishu.webhook import normalize_feishu_doc_event, verify_feishu_token
from src.core.errors import MCPError


def _dingtalk_sign(secret: str, timestamp: str) -> str:
    raw = hmac.new(secret.encode(), f"{timestamp}\n{secret}".encode(), hashlib.sha256).digest()
    return quote_plus(base64.b64encode(raw).decode())


def test_dingtalk_signature_validates():
    secret = "sec"
    timestamp = str(int(time.time() * 1000))
    verify_dingtalk_signature(secret=secret, timestamp=timestamp, sign=_dingtalk_sign(secret, timestamp))


def test_dingtalk_signature_rejects_invalid_sign():
    with pytest.raises(MCPError):
        verify_dingtalk_signature(secret="sec", timestamp=str(int(time.time() * 1000)), sign="bad")


def test_dingtalk_doc_event_normalize_and_idempotence():
    event = normalize_dingtalk_doc_event({"eventId": "evt1", "docId": "doc1", "changeType": "updated"})
    assert event == {"event_id": "evt1", "doc_id": "doc1", "change_type": "updated", "timestamp": event["timestamp"]}
    assert mark_dingtalk_processed("evt1") is False
    assert mark_dingtalk_processed("evt1") is True


def test_feishu_token_and_doc_event_normalize():
    verify_feishu_token(expected="token", token="token")
    event = normalize_feishu_doc_event(
        {"header": {"event_id": "e", "event_type": "doc.updated"}, "event": {"file_token": "file"}}
    )
    assert event["event_id"] == "e"
    assert event["doc_id"] == "file"
    assert event["change_type"] == "doc.updated"


def test_feishu_token_rejects_invalid_token_and_dedupes():
    with pytest.raises(MCPError):
        verify_feishu_token(expected="token", token="bad")
    assert mark_feishu_processed("evt2") is False
    assert mark_feishu_processed("evt2") is True