from __future__ import annotations

import pytest

from src.core.config import GlobalSettings, load_config


def test_swagger_docs_defaults_are_safe() -> None:
    settings = GlobalSettings()

    assert settings.swagger_docs_enabled is False
    assert settings.swagger_docs_host == "127.0.0.1"
    assert settings.swagger_docs_port == 8080
    assert settings.swagger_docs_paths == ["/swagger", "/docs"]
    assert settings.swagger_docs_openapi_path == "/openapi.json"
    assert settings.swagger_docs_try_it_out_enabled is True
    assert settings.swagger_docs_environment_policy == "manual"
    assert settings.core_mcp_base_url == "http://127.0.0.1:3000"


def test_swagger_docs_config_loads_from_yaml(tmp_path) -> None:
    cfg = tmp_path / "config.yaml"
    cfg.write_text(
        """
global_settings:
  swagger_docs_enabled: true
  swagger_docs_host: 0.0.0.0
  swagger_docs_port: 18080
  swagger_docs_paths:
    - /swagger
  swagger_docs_openapi_path: /openapi.json
  swagger_docs_try_it_out_enabled: false
  swagger_docs_environment_policy: development
  core_mcp_base_url: http://127.0.0.1:3000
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

    loaded = load_config(cfg, arc)

    assert loaded.global_settings.swagger_docs_enabled is True
    assert loaded.global_settings.swagger_docs_port == 18080
    assert loaded.global_settings.swagger_docs_paths == ["/swagger"]
    assert loaded.global_settings.swagger_docs_try_it_out_enabled is False


def test_swagger_docs_production_policy_disables_docs_even_if_enabled() -> None:
    settings = GlobalSettings(swagger_docs_enabled=True, swagger_docs_environment_policy="production")

    assert settings.swagger_docs_effective_enabled is False


def test_swagger_docs_rejects_invalid_paths() -> None:
    with pytest.raises(ValueError):
        GlobalSettings(swagger_docs_paths=["swagger"])