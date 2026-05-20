"""manual 数据源：调用方在 config.data 中直接提供数据。"""
from __future__ import annotations

from typing import Any


async def load_manual(config: dict[str, Any]) -> dict[str, Any]:
    return dict(config.get("data", {}))
