"""钉钉文档适配器（钉钉文档 / wiki openAPI）。

v1 实现策略：
- 走钉钉知识库 OpenAPI（https://oapi.dingtalk.com/topapi/...，及 api.dingtalk.com/v1.0/doc/...）。
- 由于真实部署需要企业开通且密钥不同，本实现保留完整的请求构造、错误映射、契约。
- 单元测试通过 respx 拦截 HTTP 实现。
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import httpx

from src.core.auth import TokenCache, with_retry
from src.core.logging import get_logger
from src.ports import (
    DocumentCreateRequest,
    DocumentEditRequest,
    DocumentInfo,
    DocumentInsertTableRequest,
    DocumentMoveRequest,
    DocumentPermissionRequest,
)
from src.ports.document_port import DocumentExportPort, DocumentPort
from src.ports.models import DocumentExportResult

from .errors import map_dingtalk_error

logger = get_logger("adapter.dingtalk.document")

_BASE = "https://api.dingtalk.com"


class DingTalkDocumentAdapter(DocumentPort, DocumentExportPort):
    platform = "dingtalk"

    def __init__(self, token_cache: TokenCache, *, retry_max: int = 3, retry_base_ms: int = 200) -> None:
        self._tokens = token_cache
        self._retry_max = retry_max
        self._retry_base_ms = retry_base_ms

    async def _headers(self, corp_id: str) -> dict[str, str]:
        token = await self._tokens.get_token("dingtalk", corp_id)
        return {"x-acs-dingtalk-access-token": token, "Content-Type": "application/json"}

    async def _request(
        self, method: str, path: str, *, corp_id: str, json: dict | None = None, params: dict | None = None
    ) -> dict[str, Any]:
        headers = await self._headers(corp_id)

        @with_retry(max_retries=self._retry_max, base_delay_ms=self._retry_base_ms, retry_on=(httpx.HTTPError,))
        async def _do() -> dict[str, Any]:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.request(method, f"{_BASE}{path}", headers=headers, json=json, params=params)
                data = resp.json() if resp.content else {}
                if resp.status_code >= 400 or data.get("code"):
                    raise map_dingtalk_error(
                        data.get("code") or resp.status_code,
                        data.get("message", "DingTalk API 错误"),
                        payload={"path": path, "status": resp.status_code},
                    )
                return data

        return await _do()

    async def create(self, req: DocumentCreateRequest) -> DocumentInfo:
        payload = {
            "title": req.title,
            "parentNodeId": req.dir_path or "/",
            "docType": "doc",
        }
        # 真实 path 示例（不同企业可能差异）：/v1.0/doc/workspaces/{workspaceId}/docs
        data = await self._request(
            "POST", "/v1.0/doc/workspaces/default/docs", corp_id=req.corp_id, json=payload
        )
        node = data.get("doc") or data
        return DocumentInfo(
            doc_id=str(node.get("nodeId") or node.get("docId") or ""),
            title=req.title,
            url=str(node.get("url", "")),
            dir_path=req.dir_path or "/",
            created_at=datetime.now(UTC),
        )

    async def edit(self, req: DocumentEditRequest) -> DocumentInfo:
        # 钉钉文档块编辑：PATCH /v1.0/doc/docs/{docId}/blocks
        await self._request(
            "PATCH", f"/v1.0/doc/docs/{req.doc_id}/blocks", corp_id=req.corp_id, json={"edits": req.edits}
        )
        return DocumentInfo(doc_id=req.doc_id, title="", url="", dir_path="")

    async def insert_table(self, req: DocumentInsertTableRequest) -> DocumentInfo:
        await self._request(
            "POST",
            f"/v1.0/doc/docs/{req.doc_id}/blocks",
            corp_id=req.corp_id,
            json={"type": "table", "columns": req.columns or [], "rows": req.rows, "insertAt": req.insert_at},
        )
        return DocumentInfo(doc_id=req.doc_id, title="", url="", dir_path="")

    async def set_permission(self, req: DocumentPermissionRequest) -> None:
        await self._request(
            "POST",
            f"/v1.0/doc/docs/{req.doc_id}/permissions",
            corp_id=req.corp_id,
            json={
                "memberId": req.member_id,
                "memberType": req.member_type,
                "role": req.role,
            },
        )

    async def move(self, req: DocumentMoveRequest) -> DocumentInfo:
        await self._request(
            "POST",
            f"/v1.0/doc/docs/{req.doc_id}/move",
            corp_id=req.corp_id,
            json={"targetParentPath": req.target_dir_path},
        )
        return DocumentInfo(doc_id=req.doc_id, title="", url="", dir_path=req.target_dir_path)

    async def export_single(self, *, corp_id: str, doc_id: str, format: str = "pdf") -> DocumentExportResult:
        data = await self._request(
            "POST", f"/v1.0/doc/docs/{doc_id}/export", corp_id=corp_id, json={"format": format}
        )
        return DocumentExportResult(
            doc_id=doc_id,
            format=format,
            download_url=str(data.get("downloadUrl", "")),
            size_bytes=int(data.get("sizeBytes", 0)),
        )

    async def export_batch(
        self, *, corp_id: str, doc_ids: list[str], format: str = "pdf"
    ) -> list[DocumentExportResult]:
        return [await self.export_single(corp_id=corp_id, doc_id=d, format=format) for d in doc_ids]
