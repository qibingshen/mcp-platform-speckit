from __future__ import annotations

import json

import respx
from httpx import Response

from src.cli.errors import EXIT_PERMISSION
from src.cli.main import run


@respx.mock
def test_cli_permission_failure_returns_permission_exit_code(capsys) -> None:
    respx.post("http://127.0.0.1:3000/mcp/tools/call").mock(
        return_value=Response(403, json={"error": "permission_denied", "message": "无权执行该操作"})
    )

    exit_code = run([
        "--output",
        "json",
        "document",
        "permission",
        "--platform",
        "dingtalk",
        "--corp-id",
        "corpDemo",
        "--doc-id",
        "doc-1",
        "--member-id",
        "u1",
    ])

    assert exit_code == EXIT_PERMISSION
    payload = json.loads(capsys.readouterr().err)
    assert payload["ok"] is False
    assert payload["error"]["code"] == "permission_denied"
    assert payload["exit_code"] == EXIT_PERMISSION
