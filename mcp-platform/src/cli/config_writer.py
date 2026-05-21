"""CLI 配置文件读写。"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from src.cli.validators import redact_sensitive
from src.core.config import AppConfig


def read_config(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return data if isinstance(data, dict) else {}


def write_config(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    AppConfig.model_validate(data)
    tmp.replace(path)


def config_summary(path: Path) -> dict[str, Any]:
    return redact_sensitive(read_config(path))


def default_feishu_app_id(path: Path) -> str | None:
    data = read_config(path)
    entries = data.get("feishu", [])
    if not isinstance(entries, list):
        return None
    app_ids = [
        entry.get("feishu_app_id")
        for entry in entries
        if isinstance(entry, dict) and entry.get("feishu_app_id")
    ]
    if len(app_ids) == 1:
        return str(app_ids[0])
    return None


def feishu_app_config_count(path: Path) -> int:
    data = read_config(path)
    entries = data.get("feishu", [])
    if not isinstance(entries, list):
        return 0
    return sum(1 for entry in entries if isinstance(entry, dict) and entry.get("feishu_app_id"))


def upsert_platform_config(path: Path, platform: str, values: dict[str, Any]) -> dict[str, Any]:
    data = read_config(path)
    data.setdefault("global_settings", {})
    key = "dingtalk" if platform == "dingtalk" else "feishu"
    items = data.setdefault(key, [])
    if not isinstance(items, list):
        items = []
        data[key] = items
    identifier = values.get("corp_id") if platform == "dingtalk" else values.get("feishu_app_id")
    match_key = "corp_id" if platform == "dingtalk" else "feishu_app_id"
    replaced = False
    for item in items:
        if item.get(match_key) == identifier:
            item.update(values)
            replaced = True
            break
    if not replaced:
        items.append(values)
    write_config(path, data)
    return data
