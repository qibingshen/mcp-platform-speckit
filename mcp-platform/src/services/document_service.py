"""文档操作服务（FR-A 系列）：调用 DocumentPort，统一审计。"""
from __future__ import annotations

import time
from typing import Any

from src.core.errors import MCPError
from src.core.logging import get_logger
from src.domain.models.report_task import TaskType
from src.domain.ports import (
    DocumentCreateRequest,
    DocumentEditRequest,
    DocumentInfo,
    DocumentInsertTableRequest,
    DocumentMoveRequest,
    DocumentPermissionRequest,
)
from src.domain.ports.models import DocumentExportResult
from src.services.registry import AdapterRegistry
from src.storage.audit_repository import AuditRepository
from src.storage.task_repository import TaskRepository

logger = get_logger("service.document")


class DocumentService:
    def __init__(self, registry: AdapterRegistry) -> None:
        self.registry = registry

    async def _audit(
        self, *, op: str, platform: str, corp_id: str, target_id: str | None,
        operator_id: str | None, result: str, duration_ms: int, payload: dict[str, Any] | None = None,
        error_code: str | None = None,
    ) -> None:
        await AuditRepository.append(
            module="document",
            platform=platform,
            corp_id=corp_id,
            operation_type=op,
            target_id=target_id,
            operator_id=operator_id,
            result=result,
            duration_ms=duration_ms,
            payload=payload,
            error_code=error_code,
        )

    async def _run(self, op: str, req, fn):
        start = time.monotonic()
        try:
            result = await fn()
            await self._audit(
                op=op, platform=req.platform, corp_id=req.corp_id,
                target_id=getattr(result, "doc_id", None) or getattr(req, "doc_id", None),
                operator_id=getattr(req, "operator_id", None),
                result="success", duration_ms=int((time.monotonic() - start) * 1000),
                payload={"title": getattr(req, "title", None), "dir_path": getattr(req, "dir_path", None)},
            )
            return result
        except MCPError as exc:
            await self._audit(
                op=op, platform=req.platform, corp_id=req.corp_id,
                target_id=getattr(req, "doc_id", None),
                operator_id=getattr(req, "operator_id", None),
                result="failure", duration_ms=int((time.monotonic() - start) * 1000),
                error_code=exc.error_code, payload={"message": exc.message},
            )
            raise

    async def create(self, req: DocumentCreateRequest) -> DocumentInfo:
        bundle = self.registry.get(req.platform)
        return await self._run("create", req, lambda: bundle.document.create(req))

    async def edit(self, req: DocumentEditRequest) -> DocumentInfo:
        bundle = self.registry.get(req.platform)
        return await self._run("edit", req, lambda: bundle.document.edit(req))

    async def insert_table(self, req: DocumentInsertTableRequest) -> DocumentInfo:
        bundle = self.registry.get(req.platform)
        return await self._run("insert_table", req, lambda: bundle.document.insert_table(req))

    async def set_permission(self, req: DocumentPermissionRequest) -> None:
        bundle = self.registry.get(req.platform)
        await self._run("set_permission", req, lambda: bundle.document.set_permission(req))

    async def move(self, req: DocumentMoveRequest) -> DocumentInfo:
        bundle = self.registry.get(req.platform)
        return await self._run("move", req, lambda: bundle.document.move(req))

    async def export(
        self, *, platform: str, corp_id: str, doc_id: str, format: str = "pdf"
    ) -> DocumentExportResult:
        bundle = self.registry.get(platform)
        start = time.monotonic()
        try:
            result = await bundle.export.export_single(corp_id=corp_id, doc_id=doc_id, format=format)
            await self._audit(
                op="export", platform=platform, corp_id=corp_id, target_id=doc_id, operator_id=None,
                result="success", duration_ms=int((time.monotonic() - start) * 1000), payload={"format": format},
            )
            return result
        except MCPError as exc:
            await self._audit(
                op="export", platform=platform, corp_id=corp_id, target_id=doc_id, operator_id=None,
                result="failure", duration_ms=int((time.monotonic() - start) * 1000),
                error_code=exc.error_code, payload={"format": format, "message": exc.message},
            )
            raise

    async def export_batch(
        self, *, platform: str, corp_id: str, doc_ids: list[str], format: str = "pdf"
    ) -> list[DocumentExportResult]:
        await TaskRepository.create(
            platform=platform,
            corp_id=corp_id,
            template_id="doc_export_batch",
            data_source_type="manual",
            data_source_config={"doc_ids": doc_ids, "format": format},
            target_dir_path="/mcp-archive/exports",
            report_title="批量文档导出",
            task_type=TaskType.DOC_EXPORT,
            triggered_by="mcp:document.export_batch",
        )
        bundle = self.registry.get(platform)
        return await bundle.export.export_batch(corp_id=corp_id, doc_ids=doc_ids, format=format)
