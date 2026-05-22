"""内存 Mock 文档适配器。"""
from __future__ import annotations

import uuid
from datetime import UTC, datetime

from src.domain.ports import (
    DocumentCreateRequest,
    DocumentEditRequest,
    DocumentInfo,
    DocumentInsertTableRequest,
    DocumentMoveRequest,
    DocumentPermissionRequest,
)
from src.domain.ports.document_port import DocumentExportPort, DocumentPort
from src.domain.ports.models import DocumentExportResult


class MockDocumentAdapter(DocumentPort, DocumentExportPort):
    platform = "mock"
    _EMPTY_DOC = {"title": "", "dir_path": "/", "content": "", "tables": [], "perms": []}

    def __init__(self) -> None:
        self.store: dict[str, dict] = {}

    def _make_url(self, doc_id: str) -> str:
        return f"mock://doc/{doc_id}"

    async def create(self, req: DocumentCreateRequest) -> DocumentInfo:
        doc_id = uuid.uuid4().hex
        self.store[doc_id] = {
            "title": req.title,
            "dir_path": req.dir_path or "/",
            "content": req.initial_content or "",
            "tables": [],
            "perms": [],
        }
        return DocumentInfo(
            doc_id=doc_id,
            title=req.title,
            url=self._make_url(doc_id),
            dir_path=req.dir_path or "/",
            created_at=datetime.now(UTC),
        )

    async def edit(self, req: DocumentEditRequest) -> DocumentInfo:
        doc = self.store.setdefault(req.doc_id, dict(self._EMPTY_DOC))
        for edit in req.edits:
            if edit.get("op") == "append":
                doc["content"] += edit.get("text", "")
        return DocumentInfo(
            doc_id=req.doc_id,
            title=doc.get("title", ""),
            url=self._make_url(req.doc_id),
            dir_path=doc.get("dir_path", "/"),
        )

    async def insert_table(self, req: DocumentInsertTableRequest) -> DocumentInfo:
        doc = self.store.setdefault(req.doc_id, dict(self._EMPTY_DOC))
        doc["tables"].append({"columns": req.columns, "rows": req.rows})
        return DocumentInfo(
            doc_id=req.doc_id,
            title=doc.get("title", ""),
            url=self._make_url(req.doc_id),
            dir_path=doc.get("dir_path", "/"),
        )

    async def set_permission(self, req: DocumentPermissionRequest) -> None:
        doc = self.store.setdefault(req.doc_id, dict(self._EMPTY_DOC))
        doc["perms"].append({"member_id": req.member_id, "type": req.member_type, "role": req.role})

    async def move(self, req: DocumentMoveRequest) -> DocumentInfo:
        doc = self.store.setdefault(req.doc_id, dict(self._EMPTY_DOC))
        doc["dir_path"] = req.target_dir_path
        return DocumentInfo(
            doc_id=req.doc_id,
            title=doc.get("title", ""),
            url=self._make_url(req.doc_id),
            dir_path=req.target_dir_path,
        )

    async def export_single(self, *, corp_id: str, doc_id: str, format: str = "pdf") -> DocumentExportResult:
        return DocumentExportResult(
            doc_id=doc_id, format=format, download_url=f"mock://export/{doc_id}.{format}", size_bytes=1024
        )

    async def export_batch(
        self, *, corp_id: str, doc_ids: list[str], format: str = "pdf"
    ) -> list[DocumentExportResult]:
        return [await self.export_single(corp_id=corp_id, doc_id=d, format=format) for d in doc_ids]
