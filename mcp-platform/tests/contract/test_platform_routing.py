"""platform 参数校验契约测试。"""
from __future__ import annotations

import pytest

from src.core.errors import InvalidPlatformError, MissingRequiredFieldError
from src.router.platform_router import validate_platform_argument


def test_platform_missing_raises():
    with pytest.raises(MissingRequiredFieldError):
        validate_platform_argument({})


def test_platform_invalid_raises():
    with pytest.raises(InvalidPlatformError):
        validate_platform_argument({"platform": "wechat"})