"""轻量级 API Key / Bearer Token 权限检查。

v1 使用 global_settings.admin_user_ids 作为内部管理凭证白名单；后续可独立扩展为
专门的 secret 配置，不影响业务层抽象。
"""
from __future__ import annotations

from fastapi import Header

from src.container import get_container
from src.core.errors import AuthError, PermissionDeniedError


def _extract_token(x_api_key: str | None, authorization: str | None) -> str | None:
    if x_api_key:
        return x_api_key
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return None


async def require_admin_token(
    x_api_key: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
) -> None:
    token = _extract_token(x_api_key, authorization)
    allowed = set(get_container().config.global_settings.admin_user_ids or [])
    if not token:
        raise AuthError("缺少 API Key 或 Bearer Token")
    if allowed and token not in allowed:
        raise PermissionDeniedError("凭证无管理员权限")