"""ReportTask 仓储。"""
from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select, update

from src.domain.models.report_task import ReportTask, TaskStatus, TaskType
from src.storage.database import session_scope


class TaskRepository:
    @staticmethod
    async def create(
        *,
        platform: str,
        corp_id: str,
        template_id: str,
        data_source_type: str,
        data_source_config: dict,
        target_dir_path: str,
        report_title: str,
        task_type: TaskType | str = TaskType.REPORT,
        triggered_by: str = "mcp:unknown",
        trace_id: str | None = None,
    ) -> ReportTask:
        task = ReportTask(
            task_id=uuid.uuid4().hex,
            task_type=task_type.value if isinstance(task_type, TaskType) else task_type,
            platform=platform,
            corp_id=corp_id,
            template_id=template_id,
            data_source_type=data_source_type,
            data_source_config=data_source_config,
            target_dir_path=target_dir_path,
            report_title=report_title,
            triggered_by=triggered_by,
            trace_id=trace_id,
            status=TaskStatus.PENDING.value,
        )
        async with session_scope() as session:
            session.add(task)
        return task

    @staticmethod
    async def update_status(
        task_id: str,
        status: TaskStatus,
        *,
        output_doc_id: str | None = None,
        output_doc_url: str | None = None,
        error_code: str | None = None,
        error_message: str | None = None,
    ) -> None:
        values: dict = {"status": status.value}
        now = datetime.now(UTC)
        if status is TaskStatus.PROCESSING:
            values["started_at"] = now
        if status in (TaskStatus.COMPLETED, TaskStatus.FAILED):
            values["completed_at"] = now
        if output_doc_id:
            values["output_doc_id"] = output_doc_id
        if output_doc_url:
            values["output_doc_url"] = output_doc_url
        if error_code:
            values["error_code"] = error_code
        if error_message:
            values["error_message"] = error_message
        async with session_scope() as session:
            await session.execute(update(ReportTask).where(ReportTask.task_id == task_id).values(**values))

    @staticmethod
    async def get(task_id: str) -> ReportTask | None:
        async with session_scope() as session:
            result = await session.execute(select(ReportTask).where(ReportTask.task_id == task_id))
            return result.scalar_one_or_none()

    @staticmethod
    async def reset_processing_to_failed(reason: str = "service_restart") -> int:
        """启动时把 processing 任务批量重置（FR-C012）。"""
        async with session_scope() as session:
            result = await session.execute(
                update(ReportTask)
                .where(ReportTask.status == TaskStatus.PROCESSING.value)
                .values(
                    status=TaskStatus.FAILED.value,
                    error_code="service_restart",
                    error_message=reason,
                    completed_at=datetime.now(UTC),
                )
            )
            return result.rowcount or 0
