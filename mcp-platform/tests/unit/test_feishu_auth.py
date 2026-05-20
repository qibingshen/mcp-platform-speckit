"""飞书鉴权单元测试。"""
from __future__ import annotations

import pytest
import respx
from httpx import Response

from src.adapters.feishu.auth import FeishuAuthService
from src.core.config import AppConfig, FeishuConfig, GlobalSettings
from src.core.errors import AuthError


def _config(app_type: str = "internal") -> AppConfig:
    extra = {"feishu_suite_key": "suite", "feishu_suite_secret": "suite-secret"} if app_type == "isv" else {}
    return AppConfig(
        dingtalk=[],
        feishu=[
            FeishuConfig(
                feishu_app_id="app",
                feishu_app_secret="secret",
                feishu_verification_token="verify",
                feishu_app_type=app_type,
                **extra,
            ),
        ],
        global_settings=GlobalSettings(),
    )


@pytest.mark.asyncio
@respx.mock
async def test_feishu_internal_fetch_token():
    respx.post("https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal").mock(
        return_value=Response(200, json={"code": 0, "tenant_access_token": "tok", "expire": 7200})
    )
    token, ttl = await FeishuAuthService(_config()).fetch("app")
    assert token == "tok"
    assert ttl == 6900


@pytest.mark.asyncio
async def test_feishu_isv_requires_app_ticket():
    with pytest.raises(AuthError):
        await FeishuAuthService(_config("isv")).fetch("app")