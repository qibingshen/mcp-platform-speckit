from __future__ import annotations

from src.docs.openapi_builder import build_openapi_document
from src.router.mcp_router import TOOLS


def test_openapi_builder_includes_all_runtime_tools() -> None:
    document = build_openapi_document()

    operation_ids = {
        operation["operationId"]
        for path_item in document["paths"].values()
        for operation in path_item.values()
    }

    assert operation_ids == {tool["name"].replace(".", "_") for tool in TOOLS}


def test_openapi_builder_preserves_required_fields_and_global_errors() -> None:
    document = build_openapi_document()
    create_operation = document["paths"]["/mcp/tools/document.create"]["post"]
    schema = create_operation["requestBody"]["content"]["application/json"]["schema"]

    assert schema["required"] == ["platform", "corp_id", "title"]
    assert schema["properties"]["platform"]["enum"] == ["dingtalk", "feishu"]
    assert "ErrorResponse" in document["components"]["schemas"]
    assert "rate_limit_exceeded" in document["components"]["schemas"]["ErrorResponse"]["properties"]["error"]["enum"]


def test_openapi_builder_groups_tools_by_domain_tags() -> None:
    document = build_openapi_document()

    assert document["paths"]["/mcp/tools/document.create"]["post"]["tags"] == ["document"]
    assert document["paths"]["/mcp/tools/report.generate"]["post"]["tags"] == ["report"]
    assert document["paths"]["/mcp/tools/robot.send"]["post"]["tags"] == ["robot"]