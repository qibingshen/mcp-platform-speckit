"""Mock 报告适配器（基于 MockDocumentAdapter 实现 ReportPort）。"""
from __future__ import annotations

from src.adapters.mock.document import MockDocumentAdapter
from src.domain.ports import DocumentCreateRequest, DocumentInsertTableRequest
from src.domain.ports.models import DocumentInfo
from src.domain.ports.report_port import ReportPort


class MockReportAdapter(ReportPort):
    platform = "mock"

    def __init__(self, doc_adapter: MockDocumentAdapter | None = None) -> None:
        self.doc = doc_adapter or MockDocumentAdapter()

    async def create_report_document(
        self,
        *,
        corp_id: str,
        title: str,
        dir_path: str,
        body_markdown: str,
        operator_id: str | None = None,
    ) -> DocumentInfo:
        return await self.doc.create(
            DocumentCreateRequest(
                platform="dingtalk", corp_id=corp_id, title=title, dir_path=dir_path,
                initial_content=body_markdown, operator_id=operator_id,
            )
        )

    async def append_table(
        self, *, corp_id: str, doc_id: str, columns: list[str], rows: list[list], section_title: str | None = None
    ) -> None:
        await self.doc.insert_table(
            DocumentInsertTableRequest(
                platform="dingtalk", corp_id=corp_id, doc_id=doc_id, columns=columns, rows=rows
            )
        )
