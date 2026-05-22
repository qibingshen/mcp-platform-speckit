from __future__ import annotations

import json

import pytest
import respx
from httpx import Response

from src.adapters.feishu.document import FeishuDocumentAdapter
from src.core.auth import TokenCache
from src.domain.ports import DocumentEditRequest, DocumentInsertTableRequest


class StaticTokenFetcher:
    async def fetch(self, _tenant_key: str) -> tuple[str, int]:
        return "token-demo", 3600


@pytest.mark.asyncio
@respx.mock
async def test_feishu_document_edit_appends_text_blocks_to_document_root() -> None:
    token_cache = TokenCache()
    token_cache.register("feishu", StaticTokenFetcher())
    route = respx.post(
        "https://open.feishu.cn/open-apis/docx/v1/documents/doc-1/blocks/doc-1/children"
    ).mock(return_value=Response(200, json={"code": 0, "data": {}}))
    adapter = FeishuDocumentAdapter(token_cache)

    result = await adapter.edit(
        DocumentEditRequest(
            platform="feishu",
            corp_id="app-1",
            doc_id="doc-1",
            edits=[{"type": "text", "text": "追加内容"}],
        )
    )

    assert result.doc_id == "doc-1"
    assert route.calls.last.request.url.params["document_revision_id"] == "-1"
    body = json.loads(route.calls.last.request.content)
    assert body["index"] == -1
    assert body["children"][0]["block_type"] == 2
    assert body["children"][0]["text"]["elements"][0]["text_run"]["content"] == "追加内容"


@pytest.mark.asyncio
@respx.mock
async def test_feishu_document_insert_table_uses_document_id_as_root_block() -> None:
    token_cache = TokenCache()
    token_cache.register("feishu", StaticTokenFetcher())
    route = respx.post(
        "https://open.feishu.cn/open-apis/docx/v1/documents/doc-1/blocks/doc-1/children"
    ).mock(return_value=Response(200, json={"code": 0, "data": {}}))
    adapter = FeishuDocumentAdapter(token_cache)

    result = await adapter.insert_table(
        DocumentInsertTableRequest(
            platform="feishu",
            corp_id="app-1",
            doc_id="doc-1",
            columns=["项目", "状态"],
            rows=[["矩阵测试", "运行中"]],
        )
    )

    assert result.doc_id == "doc-1"
    assert route.calls.last.request.url.params["document_revision_id"] == "-1"
    body = json.loads(route.calls.last.request.content)
    assert body["children"][0]["block_type"] == 31
    assert body["children"][0]["table"]["property"] == {"row_size": 2, "column_size": 2}