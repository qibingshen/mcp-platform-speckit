"""共享机器人指令注册表。

从 config/robot_commands.yaml 加载规则，提供精确匹配和前缀匹配能力。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class CommandRule:
    name: str
    aliases: tuple[str, ...]
    permission: str = "reader"
    match: str = "prefix"


class CommandRegistry:
    def __init__(self, config_path: str | Path) -> None:
        self.config_path = Path(config_path)
        self._mtime: float | None = None
        self._rules: list[CommandRule] = []
        self.reload_if_changed(force=True)

    @property
    def rules(self) -> list[CommandRule]:
        self.reload_if_changed()
        return list(self._rules)

    def reload_if_changed(self, *, force: bool = False) -> None:
        if not self.config_path.exists():
            self._rules = []
            return
        mtime = self.config_path.stat().st_mtime
        if not force and self._mtime == mtime:
            return
        raw = yaml.safe_load(self.config_path.read_text(encoding="utf-8")) or {}
        commands = raw.get("commands", raw if isinstance(raw, list) else [])
        rules: list[CommandRule] = []
        for item in commands:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name") or item.get("command") or "")
            aliases = tuple(str(v) for v in item.get("aliases", item.get("patterns", [])))
            if name:
                rules.append(CommandRule(
                    name=name,
                    aliases=aliases or (name,),
                    permission=str(item.get("permission", "reader")),
                    match=str(item.get("match", "prefix")),
                ))
        self._rules = rules
        self._mtime = mtime

    def match(self, text: str) -> CommandRule | None:
        normalized = (text or "").strip()
        for rule in self.rules:
            for alias in rule.aliases:
                if rule.match == "exact" and normalized == alias:
                    return rule
                if rule.match != "exact" and normalized.startswith(alias):
                    return rule
                if alias.startswith("regex:") and re.match(alias[6:], normalized):
                    return rule
        return None
