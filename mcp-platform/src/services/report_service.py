"""报告服务（FR-B 系列）。

实现简易报告生成全流程（用户优先级 #3）：
1. 创建 ReportTask 记录 → pending
2. 加载数据源 + 渲染模板 → markdown
3. 调用 ReportPort.create_report_document → completed/failed
4. SSE 进度推送（由 Router 持有 SSE 队列）
"""
from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any

from src.core.errors import MCPError
from src.core.logging import get_logger
from src.domain.models.report_task import TaskStatus
from src.services.registry import AdapterRegistry
from src.services.template_engine import TemplateRenderer, load_data_source
from src.storage.audit_repository import AuditRepository
from src.storage.task_repository import TaskRepository

logger = get_logger("service.report")

ProgressCallback = Callable[[str, str, dict[str, Any]], Awaitable[None]]


class ReportService:
    def __init__(
        self,
        registry: AdapterRegistry,
        renderer: TemplateRenderer,
        *,
        async_timeout_sec: int = 60,
    ) -> None:
        self.registry = registry
        self.renderer = renderer
        self.timeout_sec = async_timeout_sec
        self._listeners: list[ProgressCallback] = []

    def subscribe(self, cb: ProgressCallback) -> None:
        self._listeners.append(cb)

    async def _emit(self, task_id: str, event: str, payload: dict[str, Any]) -> None:
        for cb in self._listeners:
            try:
                await cb(task_id, event, payload)
            except Exception as exc:  # noqa: BLE001
                logger.warning("listener_error", error=str(exc))

    async def create_task(
        self,
        *,
        platform: str,
        corp_id: str,
        template_id: str,
        data_source_type: str,
        data_source_config: dict[str, Any],
        target_dir_path: str,
        report_title: str,
        triggered_by: str = "mcp:unknown",
        trace_id: str | None = None,
    ) -> str:
        # 验证 platform 与配置可用。
        self.registry.get(platform)
        task = await TaskRepository.create(
            platform=platform, corp_id=corp_id, template_id=template_id,
            data_source_type=data_source_type, data_source_config=data_source_config,
            target_dir_path=target_dir_path, report_title=report_title,
            triggered_by=triggered_by, trace_id=trace_id,
        )
        # 异步执行（带超时保护）。
        asyncio.create_task(self._run(task.task_id))
        return task.task_id

    async def _run(self, task_id: str) -> None:
        try:
            await asyncio.wait_for(self._do_run(task_id), timeout=self.timeout_sec)
        except TimeoutError:
            await TaskRepository.update_status(
                task_id, TaskStatus.FAILED, error_code="async_timeout",
                error_message=f"超过 {self.timeout_sec}s 超时阈值",
            )
            await self._emit(task_id, "failed", {"error_code": "async_timeout"})
        except Exception as exc:  # noqa: BLE001
            logger.exception("report_task_unhandled", task_id=task_id)
            await TaskRepository.update_status(
                task_id, TaskStatus.FAILED, error_code="internal_error", error_message=str(exc),
            )
            await self._emit(task_id, "failed", {"error_code": "internal_error", "message": str(exc)})

    async def _do_run(self, task_id: str) -> None:
        start = time.monotonic()
        task = await TaskRepository.get(task_id)
        if task is None:
            return
        await TaskRepository.update_status(task_id, TaskStatus.PROCESSING)
        await self._emit(task_id, "progress", {"stage": "started"})

        # 1. 加载数据
        try:
            data = await load_data_source(task.data_source_type, task.data_source_config)
        except Exception as exc:  # noqa: BLE001
            await TaskRepository.update_status(
                task_id, TaskStatus.FAILED, error_code="data_source_error", error_message=str(exc)
            )
            await self._emit(task_id, "failed", {"error_code": "data_source_error", "message": str(exc)})
            return
        await self._emit(task_id, "progress", {"stage": "data_loaded"})

        # 2. 渲染模板
        try:
            generated_at = datetime.now(UTC).isoformat()
            metadata = {
                "generated_at": generated_at,
                "data_cutoff": data.get("data_cutoff") or data.get("cutoff_at") or generated_at,
                "data_source_label": data.get("data_source_label") or task.data_source_type,
                "triggered_by": task.triggered_by,
                "report_type": task.template_id,
                "template_id": task.template_id,
            }
            body_md = self.renderer.render(
                task.template_id,
                {"data": data, "title": task.report_title, "metadata": metadata},
            )
        except Exception as exc:  # noqa: BLE001
            await TaskRepository.update_status(
                task_id, TaskStatus.FAILED, error_code="template_render_error", error_message=str(exc)
            )
            await self._emit(task_id, "failed", {"error_code": "template_render_error", "message": str(exc)})
            return
        await self._emit(task_id, "progress", {"stage": "rendered"})

        # 3. 调用平台 Adapter 创建文档
        bundle = self.registry.get(task.platform)
        try:
            info = await bundle.report.create_report_document(
                corp_id=task.corp_id, title=task.report_title,
                dir_path=task.target_dir_path, body_markdown=body_md,
            )
        except MCPError as exc:
            await TaskRepository.update_status(
                task_id, TaskStatus.FAILED, error_code=exc.error_code, error_message=exc.message
            )
            await self._emit(task_id, "failed", {"error_code": exc.error_code, "message": exc.message})
            await AuditRepository.append(
                module="report", platform=task.platform, corp_id=task.corp_id,
                operation_type="report_generate", target_id=task_id, result="failure",
                error_code=exc.error_code, duration_ms=int((time.monotonic() - start) * 1000),
                payload={"template": task.template_id},
            )
            return

        await TaskRepository.update_status(
            task_id, TaskStatus.COMPLETED, output_doc_id=info.doc_id, output_doc_url=info.url
        )
        await self._emit(task_id, "completed", {"doc_id": info.doc_id, "doc_url": info.url})
        await AuditRepository.append(
            module="report", platform=task.platform, corp_id=task.corp_id,
            operation_type="report_generate", target_id=task_id, result="success",
            duration_ms=int((time.monotonic() - start) * 1000),
            payload={"template": task.template_id, "doc_id": info.doc_id},
        )

    async def get_status(self, task_id: str):
        return await TaskRepository.get(task_id)
