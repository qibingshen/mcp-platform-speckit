"""pytest 顶层配置：加载临时 config.yaml + 内存 SQLite。"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

import pytest

pytest_plugins = ["tests.fixtures.ai_gateway"]

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture()
def sample_config(tmp_path: Path) -> Path:
    cfg = tmp_path / "config.yaml"
    cfg.write_text(
        """
global_settings:
  log_level: INFO
  null_placeholder: '—'

dingtalk:
  - corp_id: corpDemo
    app_key: keyDemo
    app_secret: secretDemo

feishu: []
""",
        encoding="utf-8",
    )
    arc = tmp_path / "archive.yml"
    arc.write_text("# empty\n", encoding="utf-8")
    return cfg
