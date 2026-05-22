"""Swagger 接口自动化测试执行引擎。"""

from __future__ import annotations

from typing import Any

from src.services.test_engines.http_executor import HTTPExecutor
from src.services.test_engines.swagger_parser import ParsedEndpointInfo


class ApiTestEngine:
    def __init__(self, executor: HTTPExecutor | None = None) -> None:
        self.executor = executor or HTTPExecutor()

    def generate_cases(self, endpoints: list[ParsedEndpointInfo]) -> list[dict[str, Any]]:
        cases: list[dict[str, Any]] = []
        for endpoint in endpoints:
            cases.append(
                {
                    "name": f"{endpoint.method} {endpoint.path}",
                    "endpoint": endpoint.model_dump(),
                    "case_type": "connectivity" if endpoint.testable else "skipped",
                    "expected": "2xx/3xx 响应" if endpoint.testable else endpoint.skip_reason,
                }
            )
        return cases

    async def run(
        self, *, base_url: str | None, endpoints: list[ParsedEndpointInfo], timeout_seconds: int, retry_count: int
    ) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        base = (base_url or "").rstrip("/")
        for index, endpoint in enumerate(endpoints, start=1):
            if not endpoint.testable:
                results.append(
                    {
                        "sequence_no": index,
                        "result_type": "single_api",
                        "status": "skipped",
                        "endpoint": endpoint.model_dump(),
                        "error_message": endpoint.skip_reason,
                    }
                )
                continue
            url = f"{base}{endpoint.path}" if base else endpoint.path
            execution = await self.executor.request(
                endpoint.method,
                url,
                timeout_seconds=timeout_seconds,
                retry_count=retry_count,
            )
            results.append(
                {
                    "sequence_no": index,
                    "result_type": "single_api",
                    "status": "passed" if execution.ok else "failed",
                    "endpoint": endpoint.model_dump(),
                    "duration_ms": execution.duration_ms,
                    "response_summary": execution.response_summary,
                    "error_message": execution.error_message,
                }
            )
        return results
