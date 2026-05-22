"""大模型统一调用与降级分析服务。"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Any, Literal

import httpx
from pydantic import SecretStr


@dataclass(slots=True)
class LLMAnalysisResult:
    analysis_type: str
    output_content: str
    status: str = "completed"
    error_message: str | None = None
    cached: bool = False

    def model_dump(self) -> dict[str, Any]:
        return asdict(self)


class LLMService:
    def __init__(
        self,
        *,
        api_url: str | None = None,
        api_key: SecretStr | str | None = None,
        model: str | None = None,
        provider: Literal["openai_compatible", "anthropic"] = "openai_compatible",
        fallback_enabled: bool = True,
        timeout_seconds: float = 90.0,
        max_tokens: int = 2048,
    ) -> None:
        self.api_url = api_url or ""
        self.api_key = api_key.get_secret_value() if isinstance(api_key, SecretStr) else api_key
        self.model = model or "default"
        self.provider = provider
        self.fallback_enabled = fallback_enabled
        self.timeout_seconds = timeout_seconds
        self.max_tokens = max_tokens
        self._cache: dict[str, LLMAnalysisResult] = {}

    async def analyze(
        self, analysis_type: str, payload: dict[str, Any], *, prompt_template: str | None = None
    ) -> LLMAnalysisResult:
        key = self._cache_key(analysis_type, payload, prompt_template)
        if key in self._cache:
            cached = self._cache[key]
            return LLMAnalysisResult(
                analysis_type=cached.analysis_type,
                output_content=cached.output_content,
                status=cached.status,
                error_message=cached.error_message,
                cached=True,
            )
        if not self.api_url:
            result = self._degraded(analysis_type, payload, "未配置大模型服务")
            self._cache[key] = result
            return result
        try:
            result = await self._call_remote(analysis_type, payload, prompt_template=prompt_template)
        except Exception as exc:  # noqa: BLE001
            if not self.fallback_enabled:
                raise
            error = str(exc) or exc.__class__.__name__
            result = self._degraded(analysis_type, payload, error)
        self._cache[key] = result
        return result

    async def generate_ui_scenario(self, page_url: str, requirement: str) -> LLMAnalysisResult:
        payload = {"page_url": page_url, "requirement": requirement}
        return await self.analyze("ui_scenario", payload)

    async def _call_remote(
        self,
        analysis_type: str,
        payload: dict[str, Any],
        *,
        prompt_template: str | None = None,
    ) -> LLMAnalysisResult:
        if self.provider == "anthropic":
            return await self._call_anthropic(payload, prompt_template=prompt_template)
        return await self._call_openai_compatible(payload, prompt_template=prompt_template)

    async def _call_openai_compatible(
        self,
        payload: dict[str, Any],
        *,
        prompt_template: str | None = None,
    ) -> LLMAnalysisResult:
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        body = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "messages": [
                {"role": "system", "content": prompt_template or "你是智能测试分析助手，请输出中文分析。"},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
        }
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(self.api_url, json=body, headers=headers)
        if response.status_code == 429:
            raise RuntimeError("大模型服务限流")
        response.raise_for_status()
        data = response.json()
        content = ""
        choices = data.get("choices") if isinstance(data, dict) else None
        if choices:
            content = choices[0].get("message", {}).get("content", "")
        if not content:
            content = json.dumps(data, ensure_ascii=False)
        return LLMAnalysisResult(analysis_type="llm", output_content=content, status="completed")

    async def _call_anthropic(
        self,
        payload: dict[str, Any],
        *,
        prompt_template: str | None = None,
    ) -> LLMAnalysisResult:
        url = self._anthropic_messages_url()
        headers = {
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
            headers["x-api-key"] = self.api_key
        body = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "system": prompt_template or "你是智能测试分析助手，请输出中文分析。",
            "messages": [{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
        }
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(url, json=body, headers=headers)
        if response.status_code == 429:
            raise RuntimeError("大模型服务限流")
        response.raise_for_status()
        data = response.json()
        return LLMAnalysisResult(analysis_type="llm", output_content=self._extract_anthropic_content(data))

    def _anthropic_messages_url(self) -> str:
        base = self.api_url.rstrip("/")
        return base if base.endswith("/v1/messages") else f"{base}/v1/messages"

    def _extract_anthropic_content(self, data: dict[str, Any]) -> str:
        content = data.get("content")
        if isinstance(content, list):
            text_parts = [item.get("text", "") for item in content if isinstance(item, dict)]
            text = "".join(text_parts).strip()
            if text:
                return text
        if isinstance(content, str):
            return content
        return json.dumps(data, ensure_ascii=False)

    def _degraded(self, analysis_type: str, payload: dict[str, Any], error: str) -> LLMAnalysisResult:
        summary = payload.get("summary") or payload.get("requirement") or json.dumps(payload, ensure_ascii=False)[:500]
        content = f"AI 分析降级：{summary}\n\n降级原因：{error}"
        return LLMAnalysisResult(
            analysis_type=analysis_type, output_content=content, status="degraded", error_message=error
        )

    def _cache_key(self, analysis_type: str, payload: dict[str, Any], prompt_template: str | None) -> str:
        raw = json.dumps(
            {"type": analysis_type, "payload": payload, "template": prompt_template}, sort_keys=True, ensure_ascii=False
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()
