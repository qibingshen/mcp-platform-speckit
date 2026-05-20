"""platform 参数校验单元测试。"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.container import set_container
from src.core.config import AppConfig, DingTalkConfig
from src.core.errors import InvalidPlatformError, MissingRequiredFieldError, PlatformDisabledError
from src.router.platform_router import validate_platform_argument


def test_platform_missing_returns_400_error_payload():
    with pytest.raises(MissingRequiredFieldError) as exc:
        validate_platform_argument({})
    assert exc.value.http_status == 400
    assert exc.value.payload["field"] == "platform"


def test_platform_invalid_returns_400_with_allowed_values():
    with pytest.raises(InvalidPlatformError) as exc:
        validate_platform_argument({"platform": "wechat"})
    assert exc.value.http_status == 400
    assert exc.value.payload["allowed"] == ["dingtalk", "feishu"]


def test_platform_disabled_reports_active_platforms():
    config = AppConfig(dingtalk=[DingTalkConfig(corp_id="corp", app_key="k", app_secret="s")])
    set_container(SimpleNamespace(config=config))
    with pytest.raises(PlatformDisabledError) as exc:
        validate_platform_argument({"platform": "feishu"})
    assert exc.value.http_status == 400
    assert exc.value.payload["active_platforms"] == ["dingtalk"]


def test_platform_valid_returns_enabled_platform():
    config = AppConfig(dingtalk=[DingTalkConfig(corp_id="corp", app_key="k", app_secret="s")])
    set_container(SimpleNamespace(config=config))
    assert validate_platform_argument({"platform": "dingtalk"}) == "dingtalk"