from __future__ import annotations

import json

import yaml

from src.cli.main import run


def test_cli_docs_port_writes_shared_swagger_config(tmp_path, capsys) -> None:
    path = tmp_path / "config.yaml"
    path.write_text("global_settings:\n  log_level: INFO\ndingtalk: []\nfeishu: []\n", encoding="utf-8")

    exit_code = run(["--config", str(path), "--output", "json", "docs", "port", "--port", "8091"])

    assert exit_code == 0
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert data["global_settings"]["swagger_docs_port"] == 8091
    payload = json.loads(capsys.readouterr().out)
    assert payload["data"]["effect"] == "restart_required"
