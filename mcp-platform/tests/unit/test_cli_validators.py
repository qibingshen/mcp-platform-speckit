from __future__ import annotations

import json

import pytest

from src.cli.validators import (
    CLIValidationError,
    load_json_argument,
    redact_sensitive,
    validate_platform,
    validate_port,
)


def test_validate_platform_accepts_supported_values() -> None:
    assert validate_platform("dingtalk") == "dingtalk"
    assert validate_platform("feishu") == "feishu"


@pytest.mark.parametrize("value", ["", "wechat", "ding"])
def test_validate_platform_rejects_unknown_values(value: str) -> None:
    with pytest.raises(CLIValidationError, match="platform"):
        validate_platform(value)


def test_validate_port_accepts_valid_range() -> None:
    assert validate_port("8080") == 8080


@pytest.mark.parametrize("value", ["0", "65536", "abc"])
def test_validate_port_rejects_invalid_range(value: str) -> None:
    with pytest.raises(CLIValidationError):
        validate_port(value)


def test_load_json_argument_reads_inline_json_and_file(tmp_path) -> None:
    assert load_json_argument('{"a": 1}') == {"a": 1}
    path = tmp_path / "payload.json"
    path.write_text(json.dumps({"b": 2}), encoding="utf-8")
    assert load_json_argument(str(path)) == {"b": 2}


def test_redact_sensitive_masks_secret_values() -> None:
    payload = {"app_secret": "secret", "nested": {"token": "abc", "normal": "ok"}}

    assert redact_sensitive(payload) == {"app_secret": "***", "nested": {"token": "***", "normal": "ok"}}
