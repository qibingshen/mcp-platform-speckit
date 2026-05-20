from __future__ import annotations

import json

import yaml

from src.cli.main import run


def test_config_init_creates_minimal_valid_yaml(tmp_path, capsys) -> None:
    path = tmp_path / "config.yaml"

    exit_code = run(["--config", str(path), "--output", "json", "config", "init"])

    assert exit_code == 0
    assert path.exists()
    payload = json.loads(capsys.readouterr().out)
    assert payload["data"]["status"] == "created"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert data["global_settings"]["log_level"] == "INFO"


def test_docs_enable_updates_swagger_config(tmp_path, capsys) -> None:
    path = tmp_path / "config.yaml"
    path.write_text("global_settings:\n  log_level: INFO\ndingtalk: []\nfeishu: []\n", encoding="utf-8")

    exit_code = run(["--config", str(path), "--output", "json", "docs", "enable"])

    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["data"]["effect"] == "restart_required"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert data["global_settings"]["swagger_docs_enabled"] is True


def test_docs_port_validates_and_updates_port(tmp_path) -> None:
    path = tmp_path / "config.yaml"
    path.write_text("global_settings:\n  log_level: INFO\ndingtalk: []\nfeishu: []\n", encoding="utf-8")

    exit_code = run(["--config", str(path), "--output", "quiet", "docs", "port", "--port", "8090"])

    assert exit_code == 0
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert data["global_settings"]["swagger_docs_port"] == 8090
