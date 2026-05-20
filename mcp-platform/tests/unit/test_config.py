"""单元测试：配置加载 + 启动校验。"""
from __future__ import annotations

import pytest

from src.core.config import load_config


def test_load_minimal_config(sample_config):
    cfg = load_config(str(sample_config), str(sample_config.parent / "archive.yml"))
    assert cfg.has_dingtalk
    assert not cfg.has_feishu
    assert cfg.active_platforms == ["dingtalk"]


def test_missing_config_exits(tmp_path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text("dingtalk: []\nfeishu: []\nglobal_settings: {}\n", encoding="utf-8")
    arc = tmp_path / "a.yml"
    arc.write_text("", encoding="utf-8")
    with pytest.raises(SystemExit):
        load_config(str(cfg), str(arc))
