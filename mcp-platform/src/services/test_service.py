"""智能测试中心应用服务。"""

from __future__ import annotations

import json
from typing import Any

from src.domain.models.test_task import TestTaskStatus
from src.domain.schemas.test import ReportDeliveryRequest, TestControlRequest, TestTaskCreateRequest
from src.services.llm_service import LLMService
from src.services.test_engines.api_engine import ApiTestEngine
from src.services.test_engines.composite_analyzer import CompositeTestAnalyzer
from src.services.test_engines.performance_engine import PerformanceEngine
from src.services.test_engines.swagger_parser import SwaggerParser
from src.services.test_engines.ui_engine import UIAutomationEngine
from src.services.test_report_service import TestReportService
from src.storage.test_repository import TestRepository, new_id


class TestService:
    __test__ = False

    def __init__(
        self,
        repository: TestRepository | None,
        llm_service: LLMService | None,
        report_service: TestReportService | None,
        *,
        swagger_parser: SwaggerParser | None = None,
        api_engine: ApiTestEngine | None = None,
        performance_engine: PerformanceEngine | None = None,
        ui_engine: UIAutomationEngine | None = None,
        composite_analyzer: CompositeTestAnalyzer | None = None,
    ) -> None:
        self.repository = repository or TestRepository()
        self.llm_service = llm_service or LLMService(fallback_enabled=True)
        self.report_service = report_service or TestReportService()
        self.swagger_parser = swagger_parser or SwaggerParser()
        self.api_engine = api_engine or ApiTestEngine()
        self.performance_engine = performance_engine or PerformanceEngine()
        self.ui_engine = ui_engine or UIAutomationEngine()
        self.composite_analyzer = composite_analyzer or CompositeTestAnalyzer()

    def validate_safety(self, request: TestTaskCreateRequest) -> None:
        if (
            "performance" in request.test_types
            and request.environment.lower() in {"prod", "production"}
            and request.risk_policy != "allow_explicit"
        ):
            raise ValueError("生产环境性能测试需要显式确认")
        if (
            request.max_rate_per_second
            and request.max_rate_per_second > 500
            and request.risk_policy != "allow_explicit"
        ):
            raise ValueError("高请求速率需要显式确认")

    async def run(self, request: TestTaskCreateRequest, *, trigger_source: str = "mcp") -> dict[str, Any]:
        self.validate_safety(request)
        task_id = await self.repository.create_task(
            {
                "test_types": request.test_types,
                "status": TestTaskStatus.PROCESSING.value,
                "trigger_source": trigger_source,
                "source_type": request.source_type,
                "target_url": request.target_url,
                "local_file_path": request.local_file_path,
                "environment": request.environment,
                "enabled": request.enabled,
                "config": request.config_summary(),
                "ai_config": request.llm.model_dump(exclude_none=True) if request.llm else {},
                "report_profile": request.report_mode,
                "push_enabled": request.push.enabled,
                "document_enabled": request.document.enabled,
                "created_by": request.created_by,
                "trace_id": new_id("trace"),
            }
        )
        try:
            execution = await self._execute(task_id, request)
            await self.repository.update_task_status(task_id, TestTaskStatus.COMPLETED.value)
            return {"task_id": task_id, "status": "completed", "progress": 100, **execution}
        except Exception as exc:  # noqa: BLE001
            await self.repository.update_task_status(task_id, TestTaskStatus.FAILED.value, error_message=str(exc))
            return {"task_id": task_id, "status": "failed", "progress": 100, "error_message": str(exc)}

    async def _execute(self, task_id: str, request: TestTaskCreateRequest) -> dict[str, Any]:
        results: list[dict[str, Any]] = []
        metrics: dict[str, Any] | None = None
        endpoints = []
        if "swagger" in request.test_types:
            parsed = await self.swagger_parser.parse(
                target_url=request.target_url, swagger_file=request.local_file_path
            )
            endpoints = parsed.endpoints
            await self.repository.save_endpoints(task_id, [endpoint.model_dump() for endpoint in endpoints])
            if request.target_url:
                results.extend(
                    await self.api_engine.run(
                        base_url=request.target_url,
                        endpoints=endpoints,
                        timeout_seconds=request.timeout_seconds,
                        retry_count=request.retry_count,
                    )
                )
            else:
                results.extend(
                    [
                        {
                            "sequence_no": index,
                            "result_type": "swagger_parse",
                            "status": "passed",
                            "endpoint": endpoint.model_dump(),
                        }
                        for index, endpoint in enumerate(endpoints, start=1)
                    ]
                )
        if "performance" in request.test_types:
            perf_samples, perf_metrics = await self.performance_engine.run(request)
            results.extend(
                {"sequence_no": len(results) + index, "result_type": "performance", **sample}
                for index, sample in enumerate(perf_samples, start=1)
            )
            metrics = perf_metrics.model_dump()
            await self.repository.save_metrics(task_id, metrics)
        if "ui" in request.test_types:
            generated = await self.llm_service.generate_ui_scenario(request.target_url or "", request.requirement or "")
            steps = self._scenario_steps(generated.output_content)
            await self.repository.save_ui_scenario(task_id, request.target_url or "", request.requirement or "", steps)
            await self.repository.save_ai_log(
                task_id,
                "ui_scenario",
                {"requirement": request.requirement},
                generated.output_content,
                generated.status,
                generated.error_message,
            )
            results.extend(await self.ui_engine.run(request.target_url or "", steps))
        composite_analysis = None
        if endpoints or "composite" in request.test_types:
            composite_analysis = await self.composite_analyzer.analyze(
                llm_service=self.llm_service,
                endpoints=endpoints,
                results=results,
                metrics=metrics,
                requirement=request.requirement,
            )
            await self.repository.save_ai_log(
                task_id,
                "composite_test_combinations",
                {"endpoint_count": len(endpoints), "results": len(results)},
                composite_analysis.get("llm_output") or "",
                composite_analysis.get("llm_status") or "unknown",
                composite_analysis.get("llm_error_message"),
            )
        await self.repository.save_results(task_id, results)
        ai_summary = await self.llm_service.analyze(
            "report_summary", {"summary": {"results": len(results), "metrics": metrics or {}}}
        )
        await self.repository.save_ai_log(
            task_id,
            "report_summary",
            {"results": len(results)},
            ai_summary.output_content,
            ai_summary.status,
            ai_summary.error_message,
        )
        report = await self.report_service.build_report(
            task_id=task_id,
            test_types=request.test_types,
            results=results,
            metrics=metrics,
            ai_summary=ai_summary.output_content,
            composite_analysis=composite_analysis,
            mode=request.report_mode,
        )
        report_id = await self.repository.save_report(report)
        return {"summary": report["summary"], "report_id": report_id}

    async def get_task(self, task_id: str) -> dict[str, Any] | None:
        return await self.repository.get_task(task_id)

    async def control(self, task_id: str, request: TestControlRequest) -> dict[str, Any]:
        status_map = {
            "pause": TestTaskStatus.PAUSED.value,
            "terminate": TestTaskStatus.TERMINATED.value,
            "retry": TestTaskStatus.PENDING.value,
        }
        status = status_map[request.action]
        await self.repository.update_task_status(task_id, status, error_message=request.reason)
        return {"task_id": task_id, "status": status}

    async def list_reports(self, *, task_id: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
        return await self.repository.list_reports(task_id=task_id, limit=limit)

    async def deliver_report(self, report_id: str, request: ReportDeliveryRequest) -> dict[str, Any]:
        reports = await self.repository.list_reports(limit=100)
        report = next((item for item in reports if item.get("report_id") == report_id), None)
        if not report:
            raise ValueError("报告不存在")
        result = await self.report_service.deliver(report, request)
        delivery_id = await self.repository.save_delivery(
            {
                "report_id": report_id,
                "platform": request.platform,
                "delivery_type": request.delivery_type,
                "target": request.target,
                "status": result.get("status", "failed"),
                "message_id": result.get("message_id"),
                "doc_url": result.get("doc_url"),
                "error_message": result.get("error_message"),
            }
        )
        return {"delivery_id": delivery_id, **result}

    def _scenario_steps(self, content: str) -> list[dict[str, Any]]:
        try:
            parsed = json.loads(content)
            if isinstance(parsed, dict) and isinstance(parsed.get("steps"), list):
                return parsed["steps"]
            if isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            return [{"action": "assert", "expected": content[:80] or "页面可访问"}]
        return [{"action": "assert", "expected": content[:80] or "页面可访问"}]
