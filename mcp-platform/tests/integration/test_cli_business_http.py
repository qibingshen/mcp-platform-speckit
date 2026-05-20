from __future__ import annotations

import json

import respx
from httpx import Response

from src.cli.main import run


@respx.mock
def test_document_create_calls_mcp_tools_call(capsys) -> None:
    route = respx.post("http://127.0.0.1:3000/mcp/tools/call").mock(
        return_value=Response(200, json={"name": "document.create", "result": {"doc_id": "doc-1"}})
    )

    exit_code = run([
        "--output",
        "json",
        "document",
        "create",
        "--platform",
        "dingtalk",
        "--corp-id",
        "corpDemo",
        "--title",
        "示例文档",
    ])

    assert exit_code == 0
    assert route.called
    request = route.calls.last.request
    assert json.loads(request.content) == {
        "name": "document.create",
        "arguments": {"platform": "dingtalk", "corp_id": "corpDemo", "title": "示例文档"},
    }
    payload = json.loads(capsys.readouterr().out)
    assert payload["data"] == {"doc_id": "doc-1"}


@respx.mock
def test_service_status_reads_health_and_ready(capsys) -> None:
    respx.get("http://127.0.0.1:3000/health").mock(return_value=Response(200, json={"status": "ok"}))
    respx.get("http://127.0.0.1:3000/ready").mock(return_value=Response(200, json={"ready": True}))

    exit_code = run(["--output", "json", "service", "status"])

    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["data"]["health"] == {"status": "ok"}
    assert payload["data"]["ready"] == {"ready": True}
