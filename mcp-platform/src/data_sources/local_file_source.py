"""local_file 数据源：本地 JSON/CSV 读取（FR-B005）。

安全要点：拒绝路径遍历，将 path 限制在 working_dir 之下。
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from src.core.errors import MCPError


def _resolve_safe(path: str, base: str | None = None) -> Path:
    base_dir = Path(base or ".").resolve()
    p = (base_dir / path).resolve()
    try:
        p.relative_to(base_dir)
    except ValueError as exc:
        raise MCPError("local_file 路径越界", payload={"path": path}) from exc
    return p


async def load_local_file(config: dict[str, Any]) -> dict[str, Any]:
    path = config.get("path")
    if not path:
        raise MCPError("local_file 数据源必须提供 path", payload={"field": "path"})
    fmt = (config.get("format") or Path(path).suffix.lstrip(".")).lower()
    base = config.get("base_dir")
    f = _resolve_safe(path, base)
    if not f.exists():
        raise MCPError("local_file 不存在", payload={"path": str(f)})
    text = f.read_text(encoding="utf-8")
    if fmt == "json":
        data = json.loads(text)
        return data if isinstance(data, dict) else {"items": data}
    if fmt == "csv":
        rows = list(csv.DictReader(text.splitlines()))
        return {"items": rows}
    raise MCPError("local_file 不支持的格式", payload={"format": fmt})
