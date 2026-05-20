"""钉钉鉴权 / access_token 获取。

实现策略：
- internal 模式：调用 gettoken（appkey/appsecret）拿到 access_token + expires_in。
- ISV 模式：corpid + suite_ticket → corp_access_token（v1 留接口骨架）。
- 通过 httpx 直接调用 OAPI，避免 SDK 同步耦合；后续可替换为 alibabacloud-dingtalk SDK 调用。
"""
from __future__ import annotations

import httpx

from src.core.auth import TokenCache, TokenFetcher
from src.core.config import AppConfig, DingTalkConfig
from src.core.errors import AuthError
from src.core.logging import get_logger

logger = get_logger("adapter.dingtalk.auth")

_DING_GETTOKEN = "https://oapi.dingtalk.com/gettoken"


class DingTalkAuthService(TokenFetcher):
    def __init__(self, app_config: AppConfig) -> None:
        self._cfg = app_config

    def _by_corp(self, corp_id: str) -> DingTalkConfig:
        c = self._cfg.dingtalk_by_corp(corp_id)
        if c is None:
            raise AuthError(f"未找到 DingTalk corp 配置：{corp_id}")
        return c

    async def fetch(self, tenant_key: str) -> tuple[str, int]:
        cfg = self._by_corp(tenant_key)
        if cfg.app_type == "internal":
            return await self._fetch_internal(cfg)
        return await self._fetch_isv(cfg)

    async def _fetch_internal(self, cfg: DingTalkConfig) -> tuple[str, int]:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                _DING_GETTOKEN,
                params={"appkey": cfg.app_key, "appsecret": cfg.app_secret.get_secret_value()},
            )
            data = resp.json()
        if data.get("errcode") != 0:
            raise AuthError(
                f"DingTalk gettoken 失败：{data.get('errmsg')}",
                payload={"errcode": data.get("errcode"), "corp_id": cfg.corp_id},
            )
        token = data["access_token"]
        ttl = int(data.get("expires_in", 7200))
        # 提前 5 分钟过期以触发刷新
        return token, max(ttl - 300, 60)

    async def _fetch_isv(self, cfg: DingTalkConfig) -> tuple[str, int]:
        # ISV 流程需 suite_ticket（来自钉钉推送），v1 留接口骨架
        raise AuthError(
            "DingTalk ISV access_token 流程需 suite_ticket 推送，v1 仅实现 internal 模式自动刷新",
            payload={"corp_id": cfg.corp_id},
        )


def register_dingtalk_token_fetcher(cache: TokenCache, app_config: AppConfig) -> DingTalkAuthService:
    svc = DingTalkAuthService(app_config)
    cache.register("dingtalk", svc)
    return svc
