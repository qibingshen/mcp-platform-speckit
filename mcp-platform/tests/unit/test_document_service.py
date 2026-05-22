"""DocumentService 审计与错误映射测试。"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.core.errors import PermissionDeniedError, ResourceNotFoundError
from src.domain.ports import DocumentCreateRequest, DocumentInfo
from src.services.document_service import DocumentService


class DummyDocumentAdapter:
    def __init__(self, error=None) -> None:
        self.error = error

    async def create(self, req):
        if self.error:
            raise self.error
        return DocumentInfo(doc_id="doc", title=req.title, url="https://doc", dir_path=req.dir_path or "/")


class DummyRegistry:
    def __init__(self, adapter) -> None:
        self.adapter = adapter
        self.requested_platforms: list[str] = []

    def get(self, platform: str):
        self.requested_platforms.append(platform)
        return SimpleNamespace(document=self.adapter)


@pytest.mark.asyncio
async def test_document_create_writes_audit_and_dispatches_platform(monkeypatch):
    calls: list[dict] = []

    async def fake_append(**kwargs):
        calls.append(kwargs)
        return "audit"

    monkeypatch.setattr("src.services.document_service.AuditRepository.append", fake_append)
    registry = DummyRegistry(DummyDocumentAdapter())
    service = DocumentService(registry)
    result = await service.create(
        DocumentCreateRequest(platform="dingtalk", corp_id="corp", title="t", dir_path="/docs")
    )
    assert result.doc_id == "doc"
    assert registry.requested_platforms == ["dingtalk"]
    assert calls[0]["operation_type"] == "create"
    assert calls[0]["result"] == "success"


@pytest.mark.asyncio
async def test_document_create_maps_not_found_to_structured_error_and_audit(monkeypatch):
    calls: list[dict] = []

    async def fake_append(**kwargs):
        calls.append(kwargs)
        return "audit"

    monkeypatch.setattr("src.services.document_service.AuditRepository.append", fake_append)
    service = DocumentService(DummyRegistry(DummyDocumentAdapter(ResourceNotFoundError("missing"))))
    with pytest.raises(ResourceNotFoundError) as exc:
        await service.create(DocumentCreateRequest(platform="dingtalk", corp_id="corp", title="t"))
    assert exc.value.error_code == "resource_not_found"
    assert calls[0]["result"] == "failure"
    assert calls[0]["error_code"] == "resource_not_found"


@pytest.mark.asyncio
async def test_document_create_maps_permission_denied(monkeypatch):
    async def fake_append(**_kwargs):
        return "audit"

    monkeypatch.setattr("src.services.document_service.AuditRepository.append", fake_append)
    service = DocumentService(DummyRegistry(DummyDocumentAdapter(PermissionDeniedError("denied"))))
    with pytest.raises(PermissionDeniedError) as exc:
        await service.create(DocumentCreateRequest(platform="dingtalk", corp_id="corp", title="t"))
    assert exc.value.error_code == "permission_denied"