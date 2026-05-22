"""智能测试中心 HTTP API。"""

from __future__ import annotations

from fastapi import APIRouter, Query

from src.container import get_container
from src.domain.schemas.test import ReportDeliveryRequest, TestControlRequest, TestTaskCreateRequest

router = APIRouter(prefix="/api/v1/tests", tags=["smart-tests"])


@router.post("/tasks")
async def create_task(request: TestTaskCreateRequest) -> dict:
    return await get_container().tests.run(request, trigger_source="http")


@router.get("/tasks/{task_id}")
async def get_task(task_id: str) -> dict:
    task = await get_container().tests.get_task(task_id)
    return task or {"task_id": task_id, "status": "not_found"}


@router.post("/tasks/{task_id}/control")
async def control_task(task_id: str, request: TestControlRequest) -> dict:
    return await get_container().tests.control(task_id, request)


@router.get("/reports")
async def list_reports(task_id: str | None = None, limit: int = Query(default=20, ge=1, le=200)) -> dict:
    return {"items": await get_container().tests.list_reports(task_id=task_id, limit=limit)}


@router.post("/reports/{report_id}/deliver")
async def deliver_report(report_id: str, request: ReportDeliveryRequest) -> dict:
    return await get_container().tests.deliver_report(report_id, request)
