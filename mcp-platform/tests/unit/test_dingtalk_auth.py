"""钉钉鉴权单元测试。"""
from __future__ import annotations

import pytest
import respx
from httpx import Response

from src.adapters.dingtalk.auth import DingTalkAuthService
from src.core.auth import TokenCache
from src.core.config import AppConfig, DingTalkConfig, GlobalSettings
from src.core.errors import AuthError


def _config(app_type: str = "internal") -> AppConfig:
    extra = {"suite_key": "suite", "suite_secret": "suite-secret"} if app_type == "isv" else {}
    return AppConfig(
        dingtalk=[
            DingTalkConfig(corp_id="corp", app_key="key", app_secret="secret", app_type=app_type, **extra),
        ],
        feishu=[],
        global_settings=GlobalSettings(),
    )


@pytest.mark.asyncio
@respx.mock
async def test_dingtalk_internal_fetch_token():
    respx.get("https://oapi.dingtalk.com/gettoken").mock(
        return_value=Response(200, json={"errcode": 0, "access_token": "tok", "expires_in": 7200})
    )
    token, ttl = await DingTalkAuthService(_config()).fetch("corp")
    assert token == "tok"
    assert ttl == 6900


@pytest.mark.asyncio
async def test_dingtalk_isv_requires_ticket():
    with pytest.raises(AuthError):
        await DingTalkAuthService(_config("isv")).fetch("corp")


@pytest.mark.asyncio
@respx.mock
async def test_token_cache_refreshes_expiring_token():
    respx.get("https://oapi.dingtalk.com/gettoken").mock(
        side_effect=[
            Response(200, json={"errcode": 0, "access_token": "tok1", "expires_in": 301}),
            Response(200, json={"errcode": 0, "access_token": "tok2", "expires_in": 7200}),
        ]
    )
    cache = TokenCache()
    cache.register("dingtalk", DingTalkAuthService(_config()))
    assert await cache.get_token("dingtalk", "corp", early_refresh_threshold_sec=300) == "tok1"
    assert await cache.get_token("dingtalk", "corp", early_refresh_threshold_sec=300) == "tok2"