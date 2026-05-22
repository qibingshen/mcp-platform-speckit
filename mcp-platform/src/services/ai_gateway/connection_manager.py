"""AI 网关连接计数与上限治理。"""

from __future__ import annotations

import asyncio
from collections import defaultdict

from src.services.ai_gateway.client_identifier import AIClientContext


class ConnectionLimitExceededError(Exception):
    """连接数超过配置上限。"""


class ConnectionManager:
    """按全局、客户端类型、客户端 ID 和 SSE 模式统计连接。"""

    def __init__(self, *, max_global: int, max_per_client_type: int, max_per_client: int, max_sse: int) -> None:
        self.max_global = max_global
        self.max_per_client_type = max_per_client_type
        self.max_per_client = max_per_client
        self.max_sse = max_sse
        self._global = 0
        self._by_client_type: dict[str, int] = defaultdict(int)
        self._by_client_id: dict[str, int] = defaultdict(int)
        self._by_mode: dict[str, int] = defaultdict(int)
        self._lock = asyncio.Lock()

    async def acquire(self, context: AIClientContext) -> None:
        async with self._lock:
            if self._global >= self.max_global:
                raise ConnectionLimitExceededError("global connection limit exceeded")
            if self._by_client_type[context.client_type] >= self.max_per_client_type:
                raise ConnectionLimitExceededError("client type connection limit exceeded")
            if self._by_client_id[context.client_id] >= self.max_per_client:
                raise ConnectionLimitExceededError("client connection limit exceeded")
            if context.connection_mode == "sse" and self._by_mode["sse"] >= self.max_sse:
                raise ConnectionLimitExceededError("sse connection limit exceeded")
            self._global += 1
            self._by_client_type[context.client_type] += 1
            self._by_client_id[context.client_id] += 1
            self._by_mode[context.connection_mode] += 1

    async def release(self, context: AIClientContext) -> None:
        async with self._lock:
            self._global = max(0, self._global - 1)
            self._by_client_type[context.client_type] = max(0, self._by_client_type[context.client_type] - 1)
            self._by_client_id[context.client_id] = max(0, self._by_client_id[context.client_id] - 1)
            self._by_mode[context.connection_mode] = max(0, self._by_mode[context.connection_mode] - 1)

    def snapshot(self) -> dict:
        return {
            "global": self._global,
            "by_client_type": dict(self._by_client_type),
            "by_client_id": dict(self._by_client_id),
            "by_mode": dict(self._by_mode),
        }
