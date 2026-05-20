"""飞书鉴权（tenant_access_token）。"""
from __future__ import annotations

import httpx

from src.core.auth import TokenCache, TokenFetcher
from src.core.config import AppConfig, FeishuConfig
from src.core.errors import AuthError
from src.core.logging import get_logger

logger = get_logger("adapter.feishu.auth")

_INTERNAL_URL = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"


class FeishuAuthService(TokenFetcher):
    def __init__(self, app_config: AppConfig) -> None:
        self._cfg = app_config

    def _by_app(self, app_id: str) -> FeishuConfig:
        c = self._cfg.feishu_by_app(app_id)
        if c is None:
            raise AuthError(f"未找到 Feishu app 配置：{app_id}")
        return c

    async def fetch(self, tenant_key: str) -> tuple[str, int]:
        cfg = self._by_app(tenant_key)
        if cfg.feishu_app_type == "internal":
            return await self._fetch_internal(cfg)
        return await self._fetch_isv(cfg)

    async def _fetch_internal(self, cfg: FeishuConfig) -> tuple[str, int]:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                _INTERNAL_URL,
                json={
                    "app_id": cfg.feishu_app_id,
                    "app_secret": cfg.feishu_app_secret.get_secret_value(),
                },
            )
            data = resp.json()
        if data.get("code") not in (0, None):
            raise AuthError(
                f"Feishu tenant_access_token 失败：{data.get('msg')}",
                payload={"code": data.get("code"), "app_id": cfg.feishu_app_id},
            )
        return data["tenant_access_token"], max(int(data.get("expire", 7200)) - 300, 60)

    async def _fetch_isv(self, cfg: FeishuConfig) -> tuple[str, int]:
        raise AuthError(
            "Feishu ISV access_token 流程需 app_ticket 推送，v1 仅实现 internal 模式自动刷新",
            payload={"app_id": cfg.feishu_app_id},
        )


def register_feishu_token_fetcher(cache: TokenCache, app_config: AppConfig) -> FeishuAuthService:
    svc = FeishuAuthService(app_config)
    cache.register("feishu", svc)
    return svc
