"""飞书文档适配器（基于 docx / drive OpenAPI）。"""
from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Any

import httpx

from src.core.auth import TokenCache, with_retry
from src.core.logging import get_logger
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

from .errors import map_feishu_error

logger = get_logger("adapter.feishu.document")

_BASE = "https://open.feishu.cn"


class FeishuDocumentAdapter(DocumentPort, DocumentExportPort):
    platform = "feishu"

    def __init__(self, token_cache: TokenCache, *, retry_max: int = 3, retry_base_ms: int = 200) -> None:
        self._tokens = token_cache
        self._retry_max = retry_max
        self._retry_base_ms = retry_base_ms

    async def _headers(self, app_id: str) -> dict[str, str]:
        token = await self._tokens.get_token("feishu", app_id)
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=utf-8"}

    async def _request(
        self, method: str, path: str, *, app_id: str, json: dict | None = None, params: dict | None = None
    ) -> dict[str, Any]:
        headers = await self._headers(app_id)

        @with_retry(max_retries=self._retry_max, base_delay_ms=self._retry_base_ms, retry_on=(httpx.HTTPError,))
        async def _do() -> dict[str, Any]:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.request(method, f"{_BASE}{path}", headers=headers, json=json, params=params)
                data = resp.json() if resp.content else {}
                if data.get("code") not in (0, None) or resp.status_code >= 400:
                    raise map_feishu_error(
                        data.get("code", resp.status_code),
                        data.get("msg", "Feishu API 错误"),
                        payload={"path": path, "status": resp.status_code},
                    )
                return data.get("data", data)

        return await _do()

    async def create(self, req: DocumentCreateRequest) -> DocumentInfo:
        # 飞书 docx：POST /open-apis/docx/v1/documents
        data = await self._request(
            "POST",
            "/open-apis/docx/v1/documents",
            app_id=req.corp_id,
            json={"folder_token": req.dir_path or "", "title": req.title},
        )
        doc = data.get("document", {})
        doc_id = str(doc.get("document_id") or "")
        return DocumentInfo(
            doc_id=doc_id,
            title=req.title,
            url=f"https://feishu.cn/docx/{doc_id}",
            dir_path=req.dir_path or "/",
            created_at=datetime.now(UTC),
        )

    async def edit(self, req: DocumentEditRequest) -> DocumentInfo:
        children: list[dict[str, Any]] = []
        for edit in req.edits:
            if "block_type" in edit:
                children.append(edit)
                continue
            text = edit.get("text") or edit.get("content")
            if text:
                children.append(
                    {
                        "block_type": 2,
                        "text": {
                            "elements": [
                                {"text_run": {"content": str(text), "text_element_style": {}}}
                            ],
                            "style": {},
                        },
                    }
                )
        if not children:
            children = req.edits
        await self._request(
            "POST",
            f"/open-apis/docx/v1/documents/{req.doc_id}/blocks/{req.doc_id}/children",
            app_id=req.corp_id,
            params={"document_revision_id": -1},
            json={"index": -1, "children": children},
        )
        return DocumentInfo(doc_id=req.doc_id, title="", url="", dir_path="")

    async def insert_table(self, req: DocumentInsertTableRequest) -> DocumentInfo:
        rows = [list(req.columns or []), *req.rows] if req.columns else req.rows
        column_count = len(req.columns or []) or max((len(row) for row in req.rows), default=1)
        row_count = len(rows)
        data = await self._request(
            "POST",
            f"/open-apis/docx/v1/documents/{req.doc_id}/blocks/{req.insert_at or req.doc_id}/children",
            app_id=req.corp_id,
            params={"document_revision_id": -1},
            json={
                "index": -1,
                "children": [{
                    "block_type": 31,  # table
                    "table": {"property": {"row_size": max(row_count, 1), "column_size": max(column_count, 1)}},
                }],
            },
        )
        table = next(
            (
                item
                for item in (data.get("children") or data.get("items") or [])
                if item.get("block_type") == 31
            ),
            None,
        )
        cells = (table or {}).get("table", {}).get("cells") or []
        for row_index, row in enumerate(rows):
            for column_index in range(column_count):
                cell_index = row_index * column_count + column_index
                if cell_index >= len(cells):
                    continue
                value = row[column_index] if column_index < len(row) else ""
                await self._request(
                    "POST",
                    f"/open-apis/docx/v1/documents/{req.doc_id}/blocks/{cells[cell_index]}/children",
                    app_id=req.corp_id,
                    params={"document_revision_id": -1},
                    json={"index": -1, "children": [self._text_block(value, bold=row_index == 0)]},
                )
                await asyncio.sleep(0.1)
        return DocumentInfo(doc_id=req.doc_id, title="", url="", dir_path="")

    def _text_block(self, content: Any, *, bold: bool = False) -> dict[str, Any]:
        text = str(content if content is not None else "-").replace("\r", " ").replace("\n", " ")[:600]
        return {
            "block_type": 2,
            "text": {
                "elements": [{"text_run": {"content": text, "text_element_style": {"bold": bold}}}],
                "style": {},
            },
        }

    async def set_permission(self, req: DocumentPermissionRequest) -> None:
        # 飞书 drive permissions
        await self._request(
            "POST",
            f"/open-apis/drive/v1/permissions/{req.doc_id}/members",
            app_id=req.corp_id,
            params={"type": "docx"},
            json={
                "member_type": req.member_type,
                "member_id": req.member_id,
                "perm": req.role,  # view / edit / full_access
            },
        )

    async def move(self, req: DocumentMoveRequest) -> DocumentInfo:
        await self._request(
            "POST",
            f"/open-apis/drive/v1/files/{req.doc_id}/move",
            app_id=req.corp_id,
            json={"folder_token": req.target_dir_path, "type": "docx"},
        )
        return DocumentInfo(doc_id=req.doc_id, title="", url="", dir_path=req.target_dir_path)

    async def export_single(self, *, corp_id: str, doc_id: str, format: str = "pdf") -> DocumentExportResult:
        data = await self._request(
            "POST",
            "/open-apis/drive/v1/export_tasks",
            app_id=corp_id,
            json={"file_extension": format, "token": doc_id, "type": "docx"},
        )
        ticket = data.get("ticket") or data.get("export_task", {}).get("ticket", "")
        return DocumentExportResult(
            doc_id=doc_id,
            format=format,
            download_url=f"https://open.feishu.cn/open-apis/drive/v1/export_tasks/{ticket}/download",
            size_bytes=0,
        )

    async def export_batch(
        self, *, corp_id: str, doc_ids: list[str], format: str = "pdf"
    ) -> list[DocumentExportResult]:
        return [await self.export_single(corp_id=corp_id, doc_id=d, format=format) for d in doc_ids]
