"""报告生成集成测试：数据源、模板、异步边界。"""
from __future__ import annotations

import asyncio
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.data_sources import register_builtin_data_sources
from src.domain.models import audit_log, conversation, report_task  # noqa: F401
from src.domain.models.report_task import TaskStatus
from src.domain.ports.models import DocumentInfo
from src.services.report_service import ReportService
from src.services.template_engine import TemplateRenderer
from src.storage.database import create_all, dispose, init_engine


class _SlowReportAdapter:
    async def create_report_document(
        self,
        *,
        corp_id: str,
        title: str,
        dir_path: str,
        body_markdown: str,
        operator_id: str | None = None,
    ) -> DocumentInfo:
        await asyncio.sleep(2)
        return DocumentInfo(doc_id="doc", title=title, url="mock://doc", dir_path=dir_path)


class _Registry:
    def get(self, platform: str):
        return SimpleNamespace(report=_SlowReportAdapter())


@pytest.fixture()
async def report_db(tmp_path: Path):
    init_engine(f"sqlite+aiosqlite:///{tmp_path / 'report.db'}")
    await create_all()
    yield
    await dispose()


def _service() -> ReportService:
    root = Path(__file__).resolve().parents[2]
    renderer = TemplateRenderer(
        [str(root / "templates"), str(root / "config" / "templates")],
        pagination_row_limit=2,
    )
    return ReportService(_Registry(), renderer, async_timeout_sec=1)


@pytest.mark.asyncio
async def test_report_generate_returns_task_id_before_timeout(report_db):
    register_builtin_data_sources()
    svc = _service()
    started = time.monotonic()
    task_id = await svc.create_task(
        platform="mock",
        corp_id="corp",
        template_id="tpl_stats",
        data_source_type="manual",
        data_source_config={
            "data": {
                "detail_columns": ["名称", "数量"],
                "detail_rows": [["A", 1], ["B", 2], ["C", 3]],
            }
        },
        target_dir_path="/reports",
        report_title="统计报告",
        triggered_by="tester",
    )
    assert task_id
    assert time.monotonic() - started < 0.5

    await asyncio.sleep(1.2)
    task = await svc.get_status(task_id)
    assert task is not None
    assert task.status == TaskStatus.FAILED.value
    assert task.error_code == "async_timeout"