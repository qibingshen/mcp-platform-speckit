"""集成测试：通过 Mock 适配器跑完整 document.create → edit → export 链路。"""
from __future__ import annotations

import pytest

from src.adapters.mock.document import MockDocumentAdapter
from src.domain.ports.models import DocumentCreateRequest, DocumentEditRequest


@pytest.mark.asyncio
async def test_mock_doc_full_lifecycle():
    adapter = MockDocumentAdapter()
    info = await adapter.create(
        DocumentCreateRequest(
            platform="dingtalk",
            corp_id="corp",
            title="测试文档",
            dir_path="/dir",
        )
    )
    assert info.doc_id
    edited = await adapter.edit(
        DocumentEditRequest(
            platform="dingtalk",
            corp_id="corp",
            doc_id=info.doc_id,
            edits=[{"op": "append", "text": "hello"}],
        )
    )
    assert edited.doc_id == info.doc_id
    exported = await adapter.export_single(corp_id="corp", doc_id=info.doc_id, format="pdf")
    assert exported.format == "pdf"
