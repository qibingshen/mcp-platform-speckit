"""智能测试中心仓储。"""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.domain.models.test_task import (
    AIAnalysisLog,
    ParsedEndpoint,
    PerformanceMetrics,
    ReportDeliveryRecord,
    TestExecutionResult,
    TestReport,
    TestTask,
    TestTaskStatus,
    UIAutomationScenario,
)


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:24]}"


class TestRepository:
    def __init__(self, session_factory: async_sessionmaker | None = None) -> None:
        self.session_factory = session_factory
        self._memory_tasks: dict[str, dict[str, Any]] = {}
        self._memory_results: dict[str, list[dict[str, Any]]] = {}
        self._memory_reports: dict[str, dict[str, Any]] = {}

    async def create_task(self, data: dict[str, Any]) -> str:
        task_id = data.get("task_id") or new_id("test")
        if not self.session_factory:
            self._memory_tasks[task_id] = {
                **data,
                "task_id": task_id,
                "status": data.get("status", TestTaskStatus.PENDING.value),
            }
            return task_id
        async with self.session_factory() as session:
            session.add(TestTask(task_id=task_id, **{key: value for key, value in data.items() if key != "task_id"}))
            await session.commit()
        return task_id

    async def get_task(self, task_id: str) -> dict[str, Any] | None:
        if not self.session_factory:
            return self._memory_tasks.get(task_id)
        async with self.session_factory() as session:
            task = await session.get(TestTask, task_id)
            return self._to_dict(task) if task else None

    async def update_task_status(self, task_id: str, status: str, *, error_message: str | None = None) -> None:
        if not self.session_factory:
            if task_id in self._memory_tasks:
                self._memory_tasks[task_id]["status"] = status
                self._memory_tasks[task_id]["error_message"] = error_message
            return
        async with self.session_factory() as session:
            await session.execute(
                update(TestTask).where(TestTask.task_id == task_id).values(status=status, error_message=error_message)
            )
            await session.commit()

    async def save_endpoints(self, task_id: str, endpoints: list[dict[str, Any]]) -> None:
        if not self.session_factory:
            self._memory_tasks.setdefault(task_id, {})["endpoints"] = endpoints
            return
        async with self.session_factory() as session:
            for endpoint in endpoints:
                session.add(ParsedEndpoint(endpoint_id=new_id("ep"), task_id=task_id, **endpoint))
            await session.commit()

    async def save_results(self, task_id: str, results: list[dict[str, Any]]) -> None:
        if not self.session_factory:
            self._memory_results.setdefault(task_id, []).extend(results)
            return
        async with self.session_factory() as session:
            for result in results:
                session.add(
                    TestExecutionResult(result_id=new_id("res"), task_id=task_id, **self._filter_result(result))
                )
            await session.commit()

    async def save_metrics(self, task_id: str, metrics: dict[str, Any]) -> None:
        if not self.session_factory:
            self._memory_tasks.setdefault(task_id, {})["metrics"] = metrics
            return
        async with self.session_factory() as session:
            session.add(PerformanceMetrics(metrics_id=new_id("met"), task_id=task_id, **metrics))
            await session.commit()

    async def save_ui_scenario(
        self, task_id: str, page_url: str, requirement: str, steps: list[dict[str, Any]]
    ) -> None:
        if not self.session_factory:
            self._memory_tasks.setdefault(task_id, {})["ui_scenario"] = steps
            return
        async with self.session_factory() as session:
            session.add(
                UIAutomationScenario(
                    scenario_id=new_id("ui"),
                    task_id=task_id,
                    page_url=page_url,
                    requirement_text=requirement,
                    steps=steps,
                )
            )
            await session.commit()

    async def save_ai_log(
        self,
        task_id: str,
        analysis_type: str,
        input_summary: dict[str, Any],
        output_content: str,
        status: str,
        error_message: str | None,
    ) -> None:
        if not self.session_factory:
            self._memory_tasks.setdefault(task_id, {}).setdefault("ai_logs", []).append(
                {"analysis_type": analysis_type, "output_content": output_content, "status": status}
            )
            return
        async with self.session_factory() as session:
            session.add(
                AIAnalysisLog(
                    analysis_id=new_id("ai"),
                    task_id=task_id,
                    analysis_type=analysis_type,
                    input_summary=input_summary,
                    output_content=output_content,
                    status=status,
                    error_message=error_message,
                )
            )
            await session.commit()

    async def save_report(self, data: dict[str, Any]) -> str:
        report_id = data.get("report_id") or new_id("rpt")
        if not self.session_factory:
            self._memory_reports[report_id] = {**data, "report_id": report_id}
            return report_id
        async with self.session_factory() as session:
            session.add(
                TestReport(report_id=report_id, **{key: value for key, value in data.items() if key != "report_id"})
            )
            await session.commit()
        return report_id

    async def list_reports(self, *, task_id: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
        if not self.session_factory:
            reports = list(self._memory_reports.values())
            if task_id:
                reports = [report for report in reports if report.get("task_id") == task_id]
            return reports[:limit]
        async with self.session_factory() as session:
            stmt = select(TestReport).order_by(TestReport.created_at.desc()).limit(limit)
            if task_id:
                stmt = stmt.where(TestReport.task_id == task_id)
            rows = (await session.execute(stmt)).scalars().all()
            return [self._to_dict(row) for row in rows]

    async def save_delivery(self, data: dict[str, Any]) -> str:
        delivery_id = data.get("delivery_id") or new_id("del")
        if not self.session_factory:
            self._memory_reports.setdefault(data["report_id"], {}).setdefault("deliveries", []).append(
                {**data, "delivery_id": delivery_id}
            )
            return delivery_id
        async with self.session_factory() as session:
            session.add(
                ReportDeliveryRecord(
                    delivery_id=delivery_id, **{key: value for key, value in data.items() if key != "delivery_id"}
                )
            )
            await session.commit()
        return delivery_id

    def _filter_result(self, result: dict[str, Any]) -> dict[str, Any]:
        allowed = {
            "endpoint_id",
            "sequence_no",
            "result_type",
            "status",
            "request_summary",
            "response_summary",
            "duration_ms",
            "retry_count",
            "assertions",
            "error_code",
            "error_message",
            "screenshot_path",
        }
        return {key: value for key, value in result.items() if key in allowed}

    def _to_dict(self, obj: Any) -> dict[str, Any]:
        return {column.name: getattr(obj, column.name) for column in obj.__table__.columns}
