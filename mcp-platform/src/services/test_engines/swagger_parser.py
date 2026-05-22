"""Swagger/OpenAPI 在线和本地文件解析。"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import httpx
import yaml


@dataclass(slots=True)
class ParsedEndpointInfo:
    path: str
    method: str
    operation_id: str | None = None
    summary: str | None = None
    parameters: list[dict[str, Any]] = field(default_factory=list)
    request_body_schema: dict[str, Any] = field(default_factory=dict)
    response_schema: dict[str, Any] = field(default_factory=dict)
    auth_required: bool = False
    risk_level: str = "read"
    testable: bool = True
    skip_reason: str | None = None

    def model_dump(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class SwaggerParseResult:
    source: str
    endpoints: list[ParsedEndpointInfo]
    errors: list[str] = field(default_factory=list)


class SwaggerParser:
    async def parse(self, *, target_url: str | None = None, swagger_file: str | None = None) -> SwaggerParseResult:
        if swagger_file:
            data = self._load_local_file(swagger_file)
            return self._parse_document(data, source=swagger_file)
        if not target_url:
            raise ValueError("target_url 或 swagger_file 必须提供一项")
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(target_url)
            response.raise_for_status()
        data = self._parse_text(response.text, target_url)
        return self._parse_document(data, source=target_url)

    def _load_local_file(self, path: str) -> dict[str, Any]:
        file_path = Path(path)
        if file_path.suffix.lower() not in {".json", ".yaml", ".yml"}:
            raise ValueError("Swagger 本地文件仅支持 JSON/YAML")
        return self._parse_text(file_path.read_text(encoding="utf-8"), path)

    def _parse_text(self, text: str, source: str) -> dict[str, Any]:
        try:
            data = json.loads(text) if source.lower().endswith(".json") else yaml.safe_load(text)
        except Exception as exc:  # noqa: BLE001
            raise ValueError(f"Swagger/OpenAPI 内容无法解析：{exc}") from exc
        if not isinstance(data, dict):
            raise ValueError("Swagger/OpenAPI 根节点必须是对象")
        return data

    def _parse_document(self, data: dict[str, Any], *, source: str) -> SwaggerParseResult:
        paths = data.get("paths") or {}
        if not isinstance(paths, dict):
            raise ValueError("Swagger/OpenAPI paths 必须是对象")
        endpoints: list[ParsedEndpointInfo] = []
        for path, path_item in paths.items():
            if not isinstance(path_item, dict):
                continue
            for method, operation in path_item.items():
                if method.lower() not in {"get", "post", "put", "patch", "delete", "head", "options"}:
                    continue
                operation = operation if isinstance(operation, dict) else {}
                risk_level = self._risk_for(method, path, operation)
                endpoints.append(
                    ParsedEndpointInfo(
                        path=str(path),
                        method=method.upper(),
                        operation_id=operation.get("operationId"),
                        summary=operation.get("summary") or operation.get("description"),
                        parameters=list(operation.get("parameters") or []),
                        request_body_schema=operation.get("requestBody") or {},
                        response_schema=operation.get("responses") or {},
                        auth_required=bool(operation.get("security") or data.get("security")),
                        risk_level=risk_level,
                        testable=risk_level != "dangerous",
                        skip_reason="破坏性接口默认跳过" if risk_level == "dangerous" else None,
                    )
                )
        return SwaggerParseResult(source=source, endpoints=endpoints)

    def _risk_for(self, method: str, path: str, operation: dict[str, Any]) -> str:
        method_lower = method.lower()
        text = f"{path} {operation.get('operationId', '')} {operation.get('summary', '')}".lower()
        if method_lower == "delete" or any(word in text for word in ["delete", "remove", "支付", "扣费"]):
            return "dangerous"
        if method_lower in {"post", "put", "patch"}:
            return "write"
        return "read"
