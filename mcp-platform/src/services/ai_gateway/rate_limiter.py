"""AI 客户端异步内存限流器。"""

from __future__ import annotations

import asyncio
import time
from collections import defaultdict, deque


class AsyncRateLimiter:
    """固定窗口内基于调用时间戳的轻量限流器。"""

    def __init__(self) -> None:
        self._calls: dict[tuple[str, str], deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def allow(self, *, scope: str, key: str, window_seconds: int, max_calls: int) -> bool:
        now = time.monotonic()
        bucket_key = (scope, key)
        async with self._lock:
            bucket = self._calls[bucket_key]
            while bucket and now - bucket[0] >= window_seconds:
                bucket.popleft()
            if len(bucket) >= max_calls:
                return False
            bucket.append(now)
            return True
