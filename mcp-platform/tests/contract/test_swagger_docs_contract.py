from __future__ import annotations

import json
from pathlib import Path

from src.core.errors import global_error_codes
from src.docs.openapi_builder import build_openapi_document

ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = ROOT.parent
CONTRACT_PATH = REPO_ROOT / "specs" / "002-dual-platform-mcp-swagger" / "contracts" / "swagger-docs.openapi.json"
ERROR_CODES_PATH = REPO_ROOT / "specs" / "002-dual-platform-mcp-swagger" / "contracts" / "error-codes.json"


def test_swagger_docs_contract_paths_are_implemented_by_builder() -> None:
    contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    generated = build_openapi_document()

    assert "/openapi.json" in contract["paths"]
    assert "/swagger/try-it-out" in contract["paths"]
    assert "/mcp/tools/document.create" in generated["paths"]
    assert "/mcp/tools/report.generate" in generated["paths"]
    assert "/mcp/tools/robot.send" in generated["paths"]


def test_error_code_contract_matches_runtime_error_metadata() -> None:
    contract = json.loads(ERROR_CODES_PATH.read_text(encoding="utf-8"))
    contract_codes = {item["code"] for item in contract["errors"]}

    assert contract_codes == {item["code"] for item in global_error_codes()}