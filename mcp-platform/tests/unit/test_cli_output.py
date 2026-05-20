from __future__ import annotations

import json

from src.cli.output import CLIErrorInfo, CLIResult, render_result


def test_cli_result_json_success_is_contract_shape() -> None:
    result = CLIResult(
        ok=True,
        command="service status",
        operation_type="diagnostic",
        trace_id="trace-1",
        data={"status": "ok"},
        exit_code=0,
    )

    payload = json.loads(render_result(result, "json"))

    assert payload == {
        "ok": True,
        "command": "service status",
        "operation_type": "diagnostic",
        "trace_id": "trace-1",
        "data": {"status": "ok"},
        "warnings": [],
        "next_steps": [],
        "exit_code": 0,
    }


def test_cli_result_quiet_success_has_no_body() -> None:
    result = CLIResult(ok=True, command="service status", operation_type="diagnostic", trace_id="trace-1")

    assert render_result(result, "quiet") == ""


def test_cli_result_failure_keeps_error_and_next_steps() -> None:
    result = CLIResult(
        ok=False,
        command="document create",
        operation_type="business",
        trace_id="trace-2",
        error=CLIErrorInfo(code="permission_denied", message="无权执行该操作", category="permission"),
        next_steps=["检查当前调用方权限"],
        exit_code=4,
    )

    payload = json.loads(render_result(result, "json"))

    assert payload["ok"] is False
    assert payload["error"]["code"] == "permission_denied"
    assert payload["next_steps"] == ["检查当前调用方权限"]
    assert payload["exit_code"] == 4
