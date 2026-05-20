"""Token 缓存与刷新调度 + 指数退避重试装饰器。"""
from __future__ import annotations

import asyncio
import random
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol

from .errors import PlatformAPIError
from .logging import get_logger

logger = get_logger("core.auth")


@dataclass
class TokenEntry:
    access_token: str
    expires_at: datetime
    platform: str
    tenant_key: str
    refreshed_at: datetime


class TokenFetcher(Protocol):
    """各平台 Auth Service 实现该协议返回 (token, ttl_seconds)。"""

    async def fetch(self, tenant_key: str) -> tuple[str, int]: ...


class TokenCache:
    """跨平台 Token 池。

    - 后台 APScheduler 每 `force_refresh_minutes`（默认 100）分钟强制刷新
    - 请求路径检测到 < `early_refresh_threshold_sec` 到期触发补偿刷新
    """

    def __init__(self) -> None:
        self._pool: dict[str, TokenEntry] = {}
        self._locks: dict[str, asyncio.Lock] = {}
        self._fetchers: dict[str, TokenFetcher] = {}

    def register(self, platform: str, fetcher: TokenFetcher) -> None:
        self._fetchers[platform] = fetcher

    def _key(self, platform: str, tenant_key: str) -> str:
        return f"{platform}:{tenant_key}"

    async def get_token(
        self,
        platform: str,
        tenant_key: str,
        early_refresh_threshold_sec: int = 300,
    ) -> str:
        key = self._key(platform, tenant_key)
        entry = self._pool.get(key)
        now = datetime.now(UTC)
        needs_refresh = (
            entry is None
            or (entry.expires_at - now).total_seconds() < early_refresh_threshold_sec
        )
        if needs_refresh:
            await self._refresh(platform, tenant_key)
            entry = self._pool[key]
        return entry.access_token

    async def _refresh(self, platform: str, tenant_key: str) -> None:
        key = self._key(platform, tenant_key)
        lock = self._locks.setdefault(key, asyncio.Lock())
        async with lock:
            fetcher = self._fetchers.get(platform)
            if fetcher is None:
                raise PlatformAPIError(f"未注册 {platform} TokenFetcher")
            token, ttl = await fetcher.fetch(tenant_key)
            now = datetime.now(UTC)
            self._pool[key] = TokenEntry(
                access_token=token,
                expires_at=now + timedelta(seconds=ttl),
                platform=platform,
                tenant_key=tenant_key,
                refreshed_at=now,
            )
            logger.info("token_refreshed", platform=platform, tenant=tenant_key, ttl=ttl)

    async def refresh_all(self) -> None:
        """APScheduler 调度入口，强制刷新所有已知 tenant。"""
        for key in list(self._pool.keys()):
            platform, tenant_key = key.split(":", 1)
            try:
                await self._refresh(platform, tenant_key)
            except Exception as exc:  # noqa: BLE001
                logger.error("token_refresh_failed", platform=platform, tenant=tenant_key, error=str(exc))

    def all_keys(self) -> list[str]:
        return list(self._pool.keys())


# -------------------------- 指数退避重试装饰器 --------------------------

def with_retry(
    max_retries: int = 3,
    base_delay_ms: int = 200,
    factor: float = 2.0,
    jitter: float = 0.1,
    retry_on: tuple[type[Exception], ...] = (Exception,),
) -> Callable[[Callable[..., Awaitable]], Callable[..., Awaitable]]:
    """指数退避重试装饰器，仅捕获 ``retry_on`` 中的异常。"""

    def decorator(func: Callable[..., Awaitable]) -> Callable[..., Awaitable]:
        async def wrapper(*args, **kwargs):  # noqa: ANN002,ANN003,ANN201
            attempt = 0
            last_exc: Exception | None = None
            while attempt <= max_retries:
                try:
                    return await func(*args, **kwargs)
                except retry_on as exc:
                    last_exc = exc
                    if attempt == max_retries:
                        break
                    delay = (base_delay_ms / 1000) * (factor ** attempt)
                    delay += random.uniform(-jitter * delay, jitter * delay)  # noqa: S311
                    logger.warning(
                        "retrying",
                        func=func.__name__,
                        attempt=attempt + 1,
                        error=str(exc),
                        delay_sec=round(delay, 3),
                    )
                    await asyncio.sleep(delay)
                    attempt += 1
            assert last_exc is not None
            raise last_exc

        wrapper.__name__ = func.__name__
        wrapper.__doc__ = func.__doc__
        return wrapper

    return decorator
