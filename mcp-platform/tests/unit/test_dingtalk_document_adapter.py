from __future__ import annotations

import json

import pytest
import respx
from httpx import Response

from src.adapters.dingtalk.document import DingTalkDocumentAdapter
from src.adapters.dingtalk.errors import map_dingtalk_error
from src.core.auth import TokenCache
from src.core.errors import PermissionDeniedError, PlatformAPIError
from src.domain.ports import (
    DocumentCreateRequest,
    DocumentEditRequest,
    DocumentInsertTableRequest,
    DocumentMoveRequest,
    DocumentPermissionRequest,
)


class StaticTokenFetcher:
    async def fetch(self, _tenant_key: str) -> tuple[str, int]:
        return "token-demo", 3600


def test_dingtalk_access_token_permission_error_maps_to_permission_denied() -> None:
    exc = map_dingtalk_error("Forbidden.AccessDenied.AccessTokenPermissionDenied", "缺少权限")

    assert isinstance(exc, PermissionDeniedError)
    assert exc.error_code == "permission_denied"


def test_dingtalk_lowercase_access_denied_error_maps_to_permission_denied() -> None:
    exc = map_dingtalk_error("forbidden.accessDenied", "缺少权限")

    assert isinstance(exc, PermissionDeniedError)
    assert exc.error_code == "permission_denied"


@pytest.mark.asyncio
@respx.mock
async def test_dingtalk_document_create_uses_name_field() -> None:
    token_cache = TokenCache()
    token_cache.register("dingtalk", StaticTokenFetcher())
    route = respx.post("https://api.dingtalk.com/v2.0/doc/spaces/default/dentries").mock(
        return_value=Response(
            200,
            json={"dentryUuid": "node-1", "name": "测试文档.adoc", "url": "https://example.com/doc"},
        )
    )
    adapter = DingTalkDocumentAdapter(token_cache)

    result = await adapter.create(
        DocumentCreateRequest(platform="dingtalk", corp_id="corp-1", title="测试文档", operator_id="user-1")
    )

    assert result.doc_id == "node-1"
    assert route.calls.last.request.headers["x-acs-dingtalk-access-token"] == "token-demo"
    assert json.loads(route.calls.last.request.content) == {
        "dentryType": "file",
        "documentType": 0,
        "name": "测试文档",
        "operatorId": "user-1",
    }


@pytest.mark.asyncio
@respx.mock
async def test_dingtalk_document_create_uses_configured_workspace_id() -> None:
    token_cache = TokenCache()
    token_cache.register("dingtalk", StaticTokenFetcher())
    route = respx.post("https://api.dingtalk.com/v2.0/doc/spaces/space-1/dentries").mock(
        return_value=Response(200, json={"dentryUuid": "node-2", "url": "https://example.com/doc2"})
    )
    adapter = DingTalkDocumentAdapter(token_cache, default_workspace_id="space-1")

    result = await adapter.create(
        DocumentCreateRequest(platform="dingtalk", corp_id="corp-1", title="测试文档", operator_id="user-1")
    )

    assert result.doc_id == "node-2"
    assert route.called


@pytest.mark.asyncio
@respx.mock
async def test_dingtalk_document_create_resolves_numeric_user_id() -> None:
    token_cache = TokenCache()
    token_cache.register("dingtalk", StaticTokenFetcher())
    respx.post("https://oapi.dingtalk.com/topapi/v2/user/get").mock(
        return_value=Response(200, json={"errcode": 0, "result": {"unionid": "union-1"}})
    )
    route = respx.post("https://api.dingtalk.com/v2.0/doc/spaces/default/dentries").mock(
        return_value=Response(200, json={"dentryUuid": "node-3", "url": "https://example.com/doc3"})
    )
    adapter = DingTalkDocumentAdapter(token_cache)

    result = await adapter.create(
        DocumentCreateRequest(platform="dingtalk", corp_id="corp-1", title="测试文档", operator_id="12345")
    )

    assert result.doc_id == "node-3"
    assert json.loads(route.calls.last.request.content)["operatorId"] == "union-1"


@pytest.mark.asyncio
@respx.mock
async def test_dingtalk_document_create_uses_default_operator_union_id() -> None:
    token_cache = TokenCache()
    token_cache.register("dingtalk", StaticTokenFetcher())
    route = respx.post("https://api.dingtalk.com/v2.0/doc/spaces/default/dentries").mock(
        return_value=Response(200, json={"dentryUuid": "node-4", "url": "https://example.com/doc4"})
    )
    adapter = DingTalkDocumentAdapter(token_cache, default_operator_union_id="union-default")

    result = await adapter.create(DocumentCreateRequest(platform="dingtalk", corp_id="corp-1", title="测试文档"))

    assert result.doc_id == "node-4"
    assert json.loads(route.calls.last.request.content)["operatorId"] == "union-default"


@pytest.mark.asyncio
@respx.mock
async def test_dingtalk_document_create_writes_initial_content_with_doc2_overwrite() -> None:
    token_cache = TokenCache()
    token_cache.register("dingtalk", StaticTokenFetcher())
    respx.post("https://api.dingtalk.com/v2.0/doc/spaces/default/dentries").mock(
        return_value=Response(
            200,
            json={"dentryUuid": "node-5", "docKey": "doc-key-5", "url": "https://example.com/doc5"},
        )
    )
    overwrite = respx.post(
        "https://api.dingtalk.com/v2.0/doc/me/suites/documents/doc-key-5/overwriteContent"
    ).mock(return_value=Response(200, json={"data": {}}))
    adapter = DingTalkDocumentAdapter(token_cache, default_operator_union_id="union-default")

    result = await adapter.create(
        DocumentCreateRequest(
            platform="dingtalk",
            corp_id="corp-1",
            title="带正文文档",
            initial_content="## 联调记录\n\n正文已写入。",
        )
    )

    assert result.doc_id == "node-5"
    assert json.loads(overwrite.calls.last.request.content) == {
        "content": "## 联调记录\n\n正文已写入。",
        "dataType": "markdown",
    }


@pytest.mark.asyncio
@respx.mock
async def test_dingtalk_document_create_uploads_markdown_when_root_dentry_configured() -> None:
    token_cache = TokenCache()
    token_cache.register("dingtalk", StaticTokenFetcher())
    upload_info = respx.post(
        "https://api.dingtalk.com/v2.0/storage/spaces/files/root-1/uploadInfos/query?unionId=union-default"
    ).mock(
        return_value=Response(
            200,
            json={
                "uploadKey": "upload-1",
                "headerSignatureInfo": {
                    "resourceUrls": ["https://upload.example.com/report"],
                    "headers": {"x-oss-token": "oss-token"},
                },
            },
        )
    )
    upload_put = respx.put("https://upload.example.com/report").mock(return_value=Response(200, text=""))
    commit = respx.post(
        "https://api.dingtalk.com/v2.0/storage/spaces/files/root-1/commit?unionId=union-default"
    ).mock(
        return_value=Response(
            200,
            json={"dentryUuid": "file-1", "name": "测试报告.md", "url": "https://example.com/report.md"},
        )
    )
    adapter = DingTalkDocumentAdapter(
        token_cache,
        default_parent_dentry_uuid="root-1",
        default_operator_union_id="union-default",
    )
    content = "## 报告\n\n正文已写入。"

    result = await adapter.create(
        DocumentCreateRequest(
            platform="dingtalk",
            corp_id="corp-1",
            title="测试报告",
            initial_content=content,
        )
    )

    assert result.doc_id == "file-1"
    assert result.url == "https://example.com/report.md"
    assert upload_info.called
    assert upload_put.calls.last.request.content == content.encode()
    assert json.loads(commit.calls.last.request.content) == {
        "uploadKey": "upload-1",
        "name": "测试报告.md",
        "option": {"size": len(content.encode()), "conflictStrategy": "AUTO_RENAME", "convertToOnlineDoc": True},
    }


@pytest.mark.asyncio
@respx.mock
async def test_dingtalk_document_edit_overwrites_markdown_content_with_doc2_api() -> None:
    token_cache = TokenCache()
    token_cache.register("dingtalk", StaticTokenFetcher())
    route = respx.post(
        "https://api.dingtalk.com/v2.0/doc/me/suites/documents/doc-1/overwriteContent"
    ).mock(return_value=Response(200, json={"data": {}}))
    adapter = DingTalkDocumentAdapter(token_cache)

    result = await adapter.edit(
        DocumentEditRequest(
            platform="dingtalk",
            corp_id="corp-1",
            doc_id="doc-1",
            edits=[{"type": "text", "text": "钉钉正文写入"}],
        )
    )

    assert result.doc_id == "doc-1"
    assert json.loads(route.calls.last.request.content) == {
        "content": "钉钉正文写入",
        "dataType": "markdown",
    }


@pytest.mark.asyncio
@respx.mock
async def test_dingtalk_document_insert_table_overwrites_markdown_table_with_doc2_api() -> None:
    token_cache = TokenCache()
    token_cache.register("dingtalk", StaticTokenFetcher())
    route = respx.post(
        "https://api.dingtalk.com/v2.0/doc/me/suites/documents/doc-1/overwriteContent"
    ).mock(return_value=Response(200, json={"data": {}}))
    adapter = DingTalkDocumentAdapter(token_cache)

    result = await adapter.insert_table(
        DocumentInsertTableRequest(
            platform="dingtalk",
            corp_id="corp-1",
            doc_id="doc-1",
            columns=["测试项", "结果"],
            rows=[["document.insert_table", "已调用"]],
        )
    )

    assert result.doc_id == "doc-1"
    assert json.loads(route.calls.last.request.content) == {
        "content": "| 测试项 | 结果 |\n| --- | --- |\n| document.insert_table | 已调用 |",
        "dataType": "markdown",
    }


@pytest.mark.asyncio
async def test_dingtalk_document_set_permission_reports_unavailable_instead_of_old_v1_api() -> None:
    adapter = DingTalkDocumentAdapter(TokenCache(), default_workspace_id="space-1")

    with pytest.raises(PlatformAPIError) as exc_info:
        await adapter.set_permission(
            DocumentPermissionRequest(
                platform="dingtalk",
                corp_id="corp-1",
                doc_id="doc-1",
                member_id="user-1",
                member_type="user",
                role="editor",
            )
        )

    assert "钉钉 doc_2.0 暂未提供" in exc_info.value.message


@pytest.mark.asyncio
@respx.mock
async def test_dingtalk_document_export_uses_doc2_submit_export_job() -> None:
    token_cache = TokenCache()
    token_cache.register("dingtalk", StaticTokenFetcher())
    route = respx.post("https://api.dingtalk.com/v2.0/doc/me/export/submit").mock(
        return_value=Response(200, json={"taskId": "task-1", "downloadUrl": "https://example.com/export.pdf"})
    )
    adapter = DingTalkDocumentAdapter(token_cache, default_operator_union_id="union-default")

    result = await adapter.export_single(corp_id="corp-1", doc_id="doc-1", format="pdf")

    assert result.doc_id == "doc-1"
    assert result.download_url == "https://example.com/export.pdf"
    assert json.loads(route.calls.last.request.content) == {
        "dentryUuid": "doc-1",
        "operatorId": "union-default",
        "targetFormat": "pdf",
    }


@pytest.mark.asyncio
@respx.mock
async def test_dingtalk_document_move_uses_doc2_move_dentry() -> None:
    token_cache = TokenCache()
    token_cache.register("dingtalk", StaticTokenFetcher())
    route = respx.post("https://api.dingtalk.com/v2.0/doc/spaces/space-1/dentries/doc-1/move").mock(
        return_value=Response(200, json={"dentryUuid": "doc-1", "url": "https://example.com/moved"})
    )
    adapter = DingTalkDocumentAdapter(
        token_cache, default_workspace_id="space-1", default_operator_union_id="union-default"
    )

    result = await adapter.move(
        DocumentMoveRequest(platform="dingtalk", corp_id="corp-1", doc_id="doc-1", target_dir_path="parent-1")
    )

    assert result.doc_id == "doc-1"
    assert json.loads(route.calls.last.request.content) == {
        "operatorId": "union-default",
        "targetSpaceId": "space-1",
        "toParentDentryId": "parent-1",
    }
