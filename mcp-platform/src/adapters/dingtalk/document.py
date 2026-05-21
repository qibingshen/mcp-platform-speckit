"""钉钉文档适配器（钉钉文档 / wiki openAPI）。"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import httpx

from src.core.auth import TokenCache, with_retry
from src.core.errors import PlatformAPIError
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

    def __init__(
        self,
        token_cache: TokenCache,
        *,
        retry_max: int = 3,
        retry_base_ms: int = 200,
        default_workspace_id: str = "default",
        default_operator_id: str | None = None,
        default_operator_union_id: str | None = None,
    ) -> None:
        self._tokens = token_cache
        self._retry_max = retry_max
        self._retry_base_ms = retry_base_ms
        self._default_space_id = default_workspace_id or "default"
        self._default_operator_id = default_operator_id
        self._default_operator_union_id = default_operator_union_id
        self._doc_keys_by_dentry_uuid: dict[str, str] = {}
        self._dentry_uuids_by_doc_key: dict[str, str] = {}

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

    async def _resolve_operator_id(self, *, corp_id: str, operator_id: str | None) -> str | None:
        if not operator_id or not operator_id.isdigit():
            return operator_id
        token = await self._tokens.get_token("dingtalk", corp_id)
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                "https://oapi.dingtalk.com/topapi/v2/user/get",
                params={"access_token": token},
                json={"userid": operator_id, "language": "zh_CN"},
            )
        data = resp.json() if resp.content else {}
        if resp.status_code >= 400 or data.get("errcode"):
            return operator_id
        result = data.get("result") or {}
        return str(result.get("unionid") or operator_id)

    async def _configured_operator_id(self, *, corp_id: str, operator_id: str | None = None) -> str | None:
        configured_operator_id = operator_id or self._default_operator_union_id or self._default_operator_id
        return await self._resolve_operator_id(corp_id=corp_id, operator_id=configured_operator_id)

    @staticmethod
    def _edits_to_markdown(edits: list[dict[str, Any]]) -> str:
        parts: list[str] = []
        for edit in edits:
            text = edit.get("markdown") or edit.get("text") or edit.get("content")
            if text is not None:
                parts.append(str(text))
        if parts:
            return "\n\n".join(parts)
        return "\n\n".join(str(edit) for edit in edits)

    @staticmethod
    def _markdown_table(columns: list[str] | None, rows: list[list[Any]]) -> str:
        width = len(columns or []) or max((len(row) for row in rows), default=1)
        headers = columns or [f"列{i + 1}" for i in range(width)]

        def cell(value: Any) -> str:
            return str(value).replace("|", "\\|").replace("\n", " ")

        lines = [
            "| " + " | ".join(cell(value) for value in headers) + " |",
            "| " + " | ".join("---" for _ in headers) + " |",
        ]
        for row in rows:
            padded = list(row) + [""] * max(width - len(row), 0)
            lines.append("| " + " | ".join(cell(value) for value in padded[:width]) + " |")
        return "\n".join(lines)

    async def _overwrite_markdown(self, *, corp_id: str, doc_id: str, content: str) -> None:
        doc_key = self._doc_keys_by_dentry_uuid.get(doc_id, doc_id)
        await self._request(
            "POST",
            f"/v2.0/doc/me/suites/documents/{doc_key}/overwriteContent",
            corp_id=corp_id,
            json={"content": content, "dataType": "markdown"},
        )

    async def create(self, req: DocumentCreateRequest) -> DocumentInfo:
        operator_id = await self._configured_operator_id(corp_id=req.corp_id, operator_id=req.operator_id)
        payload = {
            "dentryType": "file",
            "documentType": 0,
            "name": req.title,
        }
        if operator_id:
            payload["operatorId"] = operator_id
        if req.dir_path and req.dir_path != "/":
            payload["parentDentryId"] = req.dir_path
        path = f"/v2.0/doc/spaces/{self._default_space_id}/dentries"
        data = await self._request("POST", path, corp_id=req.corp_id, json=payload)
        node = data.get("doc") or data
        doc_key = node.get("docKey")
        dentry_uuid = str(node.get("dentryUuid") or node.get("nodeId") or node.get("docId") or "")
        if doc_key and dentry_uuid:
            self._doc_keys_by_dentry_uuid[dentry_uuid] = str(doc_key)
            self._dentry_uuids_by_doc_key[str(doc_key)] = dentry_uuid
        info = DocumentInfo(
            doc_id=str(dentry_uuid or node.get("dentryId") or ""),
            title=str(node.get("name") or req.title),
            url=str(node.get("url", "")),
            dir_path=req.dir_path or "/",
            created_at=datetime.now(UTC),
        )
        if req.initial_content:
            await self._overwrite_markdown(corp_id=req.corp_id, doc_id=info.doc_id, content=req.initial_content)
        return info

    async def edit(self, req: DocumentEditRequest) -> DocumentInfo:
        await self._overwrite_markdown(
            corp_id=req.corp_id,
            doc_id=req.doc_id,
            content=self._edits_to_markdown(req.edits),
        )
        return DocumentInfo(doc_id=req.doc_id, title="", url="", dir_path="")

    async def insert_table(self, req: DocumentInsertTableRequest) -> DocumentInfo:
        await self._overwrite_markdown(
            corp_id=req.corp_id,
            doc_id=req.doc_id,
            content=self._markdown_table(req.columns, req.rows),
        )
        return DocumentInfo(doc_id=req.doc_id, title="", url="", dir_path="")

    async def set_permission(self, req: DocumentPermissionRequest) -> None:
        raise PlatformAPIError(
            "钉钉 doc_2.0 暂未提供已验证的单文档成员权限设置接口；已停止调用旧版 v1.0 权限路径。",
            payload={
                "platform": "dingtalk",
                "doc_id": req.doc_id,
                "member_type": req.member_type,
                "role": req.role,
            },
        )

    async def move(self, req: DocumentMoveRequest) -> DocumentInfo:
        operator_id = await self._configured_operator_id(corp_id=req.corp_id, operator_id=req.operator_id)
        payload = {"operatorId": operator_id, "targetSpaceId": self._default_space_id}
        if req.target_dir_path and req.target_dir_path != "/":
            payload["toParentDentryId"] = req.target_dir_path
        data = await self._request(
            "POST",
            f"/v2.0/doc/spaces/{self._default_space_id}/dentries/{req.doc_id}/move",
            corp_id=req.corp_id,
            json=payload,
        )
        node = data.get("doc") or data
        return DocumentInfo(
            doc_id=str(node.get("dentryUuid") or node.get("dentryId") or req.doc_id),
            title=str(node.get("name") or ""),
            url=str(node.get("url") or ""),
            dir_path=req.target_dir_path,
        )

    async def export_single(self, *, corp_id: str, doc_id: str, format: str = "pdf") -> DocumentExportResult:
        operator_id = await self._configured_operator_id(corp_id=corp_id)
        target_format = {"word": "docx"}.get(format, format)
        dentry_uuid = self._dentry_uuids_by_doc_key.get(doc_id, doc_id)
        data = await self._request(
            "POST",
            "/v2.0/doc/me/export/submit",
            corp_id=corp_id,
            json={"dentryUuid": dentry_uuid, "operatorId": operator_id, "targetFormat": target_format},
        )
        task_id = str(data.get("taskId") or data.get("jobId") or "")
        return DocumentExportResult(
            doc_id=doc_id,
            format=format,
            download_url=str(data.get("downloadUrl") or f"dingtalk://export-task/{task_id}"),
            size_bytes=int(data.get("sizeBytes", 0)),
        )

    async def export_batch(
        self, *, corp_id: str, doc_ids: list[str], format: str = "pdf"
    ) -> list[DocumentExportResult]:
        return [await self.export_single(corp_id=corp_id, doc_id=d, format=format) for d in doc_ids]
