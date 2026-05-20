"""平台参数校验工具。

上层 MCP 路由只关心统一 platform 字段，不感知平台 SDK 差异。
"""
from __future__ import annotations

from src.container import get_container
from src.core.errors import InvalidPlatformError, MissingRequiredFieldError, PlatformDisabledError

ALLOWED_PLATFORMS = ("dingtalk", "feishu")


def validate_platform_argument(args: dict) -> str:
    platform = args.get("platform")
    if not platform:
        raise MissingRequiredFieldError(
            "缺少必填参数：platform",
            payload={"field": "platform", "allowed": list(ALLOWED_PLATFORMS)},
        )
    if platform not in ALLOWED_PLATFORMS:
        raise InvalidPlatformError(
            f"非法 platform：{platform}",
            payload={"field": "platform", "allowed": list(ALLOWED_PLATFORMS)},
        )
    active = get_container().config.active_platforms
    if platform not in active:
        raise PlatformDisabledError(
            f"平台未启用：{platform}",
            payload={"field": "platform", "active_platforms": active},
        )
    return platform