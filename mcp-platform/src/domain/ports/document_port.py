"""文档操作 Port（钉钉/飞书适配器必须实现）。"""
from __future__ import annotations

from abc import ABC, abstractmethod

from .models import (
    DocumentCreateRequest,
    DocumentEditRequest,
    DocumentExportResult,
    DocumentInfo,
    DocumentInsertTableRequest,
    DocumentMoveRequest,
    DocumentPermissionRequest,
)


class DocumentPort(ABC):
    """文档基础操作接口。"""

    platform: str

    @abstractmethod
    async def create(self, req: DocumentCreateRequest) -> DocumentInfo: ...

    @abstractmethod
    async def edit(self, req: DocumentEditRequest) -> DocumentInfo: ...

    @abstractmethod
    async def insert_table(self, req: DocumentInsertTableRequest) -> DocumentInfo: ...

    @abstractmethod
    async def set_permission(self, req: DocumentPermissionRequest) -> None: ...

    @abstractmethod
    async def move(self, req: DocumentMoveRequest) -> DocumentInfo: ...


class DocumentExportPort(ABC):
    """文档导出接口（单文档/批量）。"""

    platform: str

    @abstractmethod
    async def export_single(
        self, *, corp_id: str, doc_id: str, format: str = "pdf"
    ) -> DocumentExportResult: ...

    @abstractmethod
    async def export_batch(
        self, *, corp_id: str, doc_ids: list[str], format: str = "pdf"
    ) -> list[DocumentExportResult]: ...
