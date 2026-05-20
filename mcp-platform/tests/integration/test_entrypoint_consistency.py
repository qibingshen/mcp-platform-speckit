from __future__ import annotations

import json

import respx
from httpx import Response

from src.cli.main import run
from tests.helpers.entrypoint_contracts import assert_cli_business_tools_match_mcp


@respx.mock
def test_cli_document_create_uses_same_mcp_tool_contract(capsys) -> None:
    assert_cli_business_tools_match_mcp()
    route = respx.post("http://127.0.0.1:3000/mcp/tools/call").mock(
        return_value=Response(200, json={"name": "document.create", "result": {"doc_id": "doc-1"}})
    )

    exit_code = run([
        "--trace-id",
        "trace-consistency",
        "--output",
        "json",
        "document",
        "create",
        "--platform",
        "dingtalk",
        "--corp-id",
        "corpDemo",
        "--title",
        "一致性文档",
    ])

    assert exit_code == 0
    body = json.loads(route.calls.last.request.content)
    assert body["name"] == "document.create"
    payload = json.loads(capsys.readouterr().out)
    assert payload["trace_id"] == "trace-consistency"
    assert payload["data"] == {"doc_id": "doc-1"}
