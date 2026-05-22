"""AI 网关配置加载测试。"""

from __future__ import annotations

from pathlib import Path

from src.core.config import load_ai_gateway_config


def test_load_ai_gateway_config_from_yaml_template() -> None:
    config = load_ai_gateway_config(Path("config/ai-clients.example.yaml"))

    assert config.ai_gateway.enabled is True
    assert config.client_profiles[0].client_id == "generic_mcp_ide"
    assert config.adapter_rules[0].rule_id == "mcp_standard_json"
    assert config.access_policies[0].policy_id == "ide_standard"
