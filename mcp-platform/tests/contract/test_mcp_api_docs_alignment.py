"""MCP API 文档与运行时 Tool 契约一致性测试。"""

from __future__ import annotations

import json
import re
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.core.errors import install_error_handlers
from src.router.mcp_router import TOOLS, router

ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = ROOT.parent
DOC_PATH = ROOT / "docs" / "mcp-api.md"
CONTRACT_PATH = REPO_ROOT / "specs" / "001-mcp-core-modules" / "contracts" / "mcp-tools.swagger.json"


def _contract() -> dict:
    return json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))


def _runtime_tools() -> dict[str, dict]:
    return {tool["name"]: tool for tool in TOOLS}


def _markdown_tool_headings() -> set[str]:
    text = DOC_PATH.read_text(encoding="utf-8")
    return set(re.findall(r"^### ((?:document|report|robot|test)\.[a-z_]+)$", text, flags=re.MULTILINE))


def test_runtime_markdown_and_swagger_tool_indexes_match() -> None:
    runtime_names = set(_runtime_tools())
    contract_names = {tool["name"] for tool in _contract()["x-mcp-tools"]}
    markdown_names = _markdown_tool_headings()

    assert contract_names == runtime_names
    assert markdown_names == runtime_names


def test_swagger_tool_contracts_include_runtime_required_fields_and_full_external_docs() -> None:
    runtime_tools = _runtime_tools()
    for contract_tool in _contract()["x-mcp-tools"]:
        runtime_schema = runtime_tools[contract_tool["name"]]["input_schema"]
        assert contract_tool["required"] == runtime_schema["required"]
        assert contract_tool["parameters"] == runtime_schema["properties"]
        assert contract_tool["response"]
        assert contract_tool["errors"]
        assert contract_tool["examples"]["request"]["name"] == contract_tool["name"]
        assert "arguments" in contract_tool["examples"]["request"]


def test_swagger_global_errors_cover_rate_limit_contract() -> None:
    contract = _contract()
    error_enum = contract["components"]["schemas"]["ErrorResponse"]["properties"]["error"]["enum"]

    assert "rate_limit_exceeded" in error_enum
    assert "429" in contract["paths"]["/mcp/tools/call"]["post"]["responses"]


def test_tools_list_returns_runtime_contract_with_mcp_version_header() -> None:
    app = FastAPI()
    install_error_handlers(app)
    app.include_router(router)
    client = TestClient(app)

    response = client.post("/mcp/tools/list")

    assert response.status_code == 200
    assert response.headers["X-MCP-Version"] == "1.0.0"
    assert {tool["name"] for tool in response.json()["tools"]} == set(_runtime_tools())


def test_tools_call_missing_name_failure_shape_matches_docs() -> None:
    app = FastAPI()
    install_error_handlers(app)
    app.include_router(router)
    client = TestClient(app)

    response = client.post("/mcp/tools/call", json={"arguments": {}})

    assert response.status_code == 400
    assert response.json()["error"] == "missing_required_field"
    assert response.json()["field"] == "name"
    assert "missing" not in response.json()
