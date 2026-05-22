"""报告生成（创建文档 + 写入模板内容）的特化 Port。"""
from __future__ import annotations

from abc import ABC, abstractmethod

from .models import DocumentInfo


class ReportPort(ABC):
    """报告 Port。

    实现策略：组合 DocumentPort.create + DocumentPort.edit + 模板渲染器。
    """

    platform: str

    @abstractmethod
    async def create_report_document(
        self,
        *,
        corp_id: str,
        title: str,
        dir_path: str,
        body_markdown: str,
        operator_id: str | None = None,
    ) -> DocumentInfo: ...

    @abstractmethod
    async def append_table(
        self,
        *,
        corp_id: str,
        doc_id: str,
        columns: list[str],
        rows: list[list],
        section_title: str | None = None,
    ) -> None: ...
