"""接口性能测试引擎与指标计算。"""

from __future__ import annotations

import asyncio
import time
from dataclasses import asdict, dataclass
from math import ceil
from typing import Any

from src.domain.schemas.test import TestTaskCreateRequest
from src.services.test_engines.http_executor import HTTPExecutor


@dataclass(slots=True)
class PerformanceMetricsSummary:
    qps: float
    rt_avg_ms: float
    rt_min_ms: float
    rt_max_ms: float
    latency_avg_ms: float
    tp90_ms: float
    tp95_ms: float
    tp99_ms: float
    success_rate: float
    error_rate: float
    throughput_bytes_per_sec: float
    sample_count: int

    def model_dump(self) -> dict[str, Any]:
        return asdict(self)


def _percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, ceil((percentile / 100) * len(ordered)) - 1))
    return float(ordered[index])


def calculate_metrics(samples: list[dict[str, Any]], *, elapsed_seconds: float) -> PerformanceMetricsSummary:
    count = len(samples)
    if count == 0:
        return PerformanceMetricsSummary(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    durations = [float(item.get("duration_ms") or 0) for item in samples]
    success_count = sum(1 for item in samples if item.get("status") == "passed")
    total_bytes = sum(int(item.get("response_bytes") or 0) for item in samples)
    elapsed = max(elapsed_seconds, 0.001)
    return PerformanceMetricsSummary(
        qps=count / elapsed,
        rt_avg_ms=sum(durations) / count,
        rt_min_ms=min(durations),
        rt_max_ms=max(durations),
        latency_avg_ms=sum(durations) / count,
        tp90_ms=_percentile(durations, 90),
        tp95_ms=_percentile(durations, 95),
        tp99_ms=_percentile(durations, 99),
        success_rate=success_count / count,
        error_rate=(count - success_count) / count,
        throughput_bytes_per_sec=total_bytes / elapsed,
        sample_count=count,
    )


class PerformanceEngine:
    def __init__(self, executor: HTTPExecutor | None = None) -> None:
        self.executor = executor or HTTPExecutor()

    async def run(self, request: TestTaskCreateRequest) -> tuple[list[dict[str, Any]], PerformanceMetricsSummary]:
        if request.environment.lower() in {"prod", "production"} and request.risk_policy != "allow_explicit":
            raise ValueError("生产环境性能测试需要显式确认")
        total = request.request_total or max(1, (request.duration_seconds or 1) * request.concurrency)
        total = min(total, 1000)
        concurrency = min(request.concurrency, 50)
        semaphore = asyncio.Semaphore(concurrency)
        samples: list[dict[str, Any]] = []
        started = time.monotonic()

        async def _one() -> None:
            async with semaphore:
                if request.max_rate_per_second:
                    await asyncio.sleep(1 / request.max_rate_per_second)
                result = await self.executor.request(
                    "GET",
                    request.target_url or "",
                    timeout_seconds=request.timeout_seconds,
                    retry_count=request.retry_count,
                )
                samples.append(
                    {
                        "duration_ms": result.duration_ms,
                        "status": "passed" if result.ok else "failed",
                        "response_bytes": result.response_bytes,
                        "error_message": result.error_message,
                    }
                )

        await asyncio.gather(*[_one() for _ in range(total)])
        elapsed = time.monotonic() - started
        return samples, calculate_metrics(samples, elapsed_seconds=elapsed)
