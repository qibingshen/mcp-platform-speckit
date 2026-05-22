"""飞书文档集成测试：使用 Mock 路径验证与钉钉对等生命周期。"""
from __future__ import annotations

import pytest

from src.adapters.mock.document import MockDocumentAdapter
from src.domain.ports.models import DocumentCreateRequest, DocumentEditRequest


@pytest.mark.asyncio
async def test_feishu_mock_doc_full_lifecycle():
    adapter = MockDocumentAdapter()
    info = await adapter.create(
        DocumentCreateRequest(platform="feishu", corp_id="app", title="飞书测试文档", dir_path="/dir")
    )
    edited = await adapter.edit(
        DocumentEditRequest(
            platform="feishu",
            corp_id="app",
            doc_id=info.doc_id,
            edits=[{"op": "append", "text": "hello"}],
        )
    )
    exported = await adapter.export_single(corp_id="app", doc_id=edited.doc_id, format="pdf")
    assert exported.doc_id == info.doc_id


def test_feishu_error_code_contract():
    from src.adapters.feishu.errors import map_feishu_error

    exc = map_feishu_error({"code": 99991663, "msg": "not found"})
    assert exc.error_code == "resource_not_found"