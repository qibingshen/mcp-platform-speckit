"""Webhook 签名、Token 与幂等处理集成测试。"""
from __future__ import annotations

import base64
import hashlib
import hmac
import time
from types import SimpleNamespace
from urllib.parse import quote_plus

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.container import set_container
from src.core.config import AppConfig, DingTalkConfig, FeishuConfig
from src.core.errors import install_error_handlers
from src.router import webhook_router


def _sign(secret: str, timestamp: str) -> str:
    digest = hmac.new(secret.encode(), f"{timestamp}\n{secret}".encode(), hashlib.sha256).digest()
    return quote_plus(base64.b64encode(digest).decode())


def _client(monkeypatch, audit_calls: list[dict]) -> TestClient:
    config = AppConfig(
        dingtalk=[DingTalkConfig(corp_id="corp", app_key="k", app_secret="s", robot_webhook_token="sec")],
        feishu=[FeishuConfig(feishu_app_id="app", feishu_app_secret="s", feishu_verification_token="token")],
    )
    set_container(SimpleNamespace(config=config))

    async def fake_append(**kwargs):
        audit_calls.append(kwargs)
        return "audit-id"

    async def fake_broadcast(_event, _payload):
        return None

    monkeypatch.setattr(webhook_router.AuditRepository, "append", fake_append)
    monkeypatch.setattr(webhook_router, "broadcast_sse", fake_broadcast)
    app = FastAPI()
    install_error_handlers(app)
    app.include_router(webhook_router.router)
    return TestClient(app)


def test_dingtalk_valid_signature_invalid_signature_and_replay(monkeypatch):
    audit_calls: list[dict] = []
    client = _client(monkeypatch, audit_calls)
    timestamp = str(int(time.time() * 1000))
    body = {"event_id": "hmac-evt", "doc_id": "doc", "change_type": "updated", "timestamp": 1}

    headers = {"timestamp": timestamp, "sign": _sign("sec", timestamp)}
    ok = client.post("/webhook/dingtalk/events/corp", json=body, headers=headers)
    assert ok.status_code == 200
    assert len(audit_calls) == 1

    duplicate = client.post("/webhook/dingtalk/events/corp", json=body, headers=headers)
    assert duplicate.json()["duplicate"] is True
    assert len(audit_calls) == 1

    bad = client.post(
        "/webhook/dingtalk/events/corp",
        json={"event_id": "bad"},
        headers={"timestamp": timestamp, "sign": "bad"},
    )
    assert bad.status_code == 400


def test_feishu_verification_token(monkeypatch):
    audit_calls: list[dict] = []
    client = _client(monkeypatch, audit_calls)
    body = {
        "token": "token",
        "header": {"event_id": "fei-evt", "event_type": "doc.updated"},
        "event": {"file_token": "doc"},
    }
    ok = client.post("/webhook/feishu/events/app", json=body)
    assert ok.status_code == 200
    assert ok.json()["event"]["doc_id"] == "doc"
    bad = client.post("/webhook/feishu/events/app", json={"token": "bad"})
    assert bad.status_code == 400