"""单元测试：报告模板基础能力。"""
from __future__ import annotations

from pathlib import Path

import pytest

from src.services.template_engine import TemplateRenderer, load_data_source, register_data_source


def _renderer(null_placeholder: str = "N/A", pagination_row_limit: int = 2) -> TemplateRenderer:
    root = Path(__file__).resolve().parents[2]
    return TemplateRenderer(
        [str(root / "templates"), str(root / "config" / "templates")],
        null_placeholder=null_placeholder,
        pagination_row_limit=pagination_row_limit,
    )


def test_report_template_null_placeholder():
    renderer = _renderer()
    out = renderer.render("daily_report", {"title": "日报", "data": {}})
    assert "N/A" in out


def test_yaml_template_loads_metadata_and_fields():
    out = _renderer().render(
        "tpl_daily",
        {
            "title": "日报",
            "data": {"summary_text": "完成核心模块", "highlights": ["A", "B"]},
            "metadata": {
                "generated_at": "2026-05-20T00:00:00Z",
                "data_cutoff": "2026-05-19",
                "data_source_label": "manual",
                "triggered_by": "tester",
            },
        },
    )
    assert "生成时间：2026-05-20T00:00:00Z" in out
    assert "完成核心模块" in out
    assert "- A" in out


def test_yaml_stats_pagination_does_not_truncate():
    out = _renderer(pagination_row_limit=2).render(
        "tpl_stats",
        {
            "title": "统计",
            "data": {
                "detail_columns": ["名称", "数量"],
                "detail_rows": [["A", 1], ["B", 2], ["C", 3]],
            },
            "metadata": {"generated_at": "t", "data_cutoff": "c", "data_source_label": "s", "triggered_by": "u"},
        },
    )
    assert "### 第 1 页" in out
    assert "### 第 2 页" in out
    assert "| C | 3 |" in out


@pytest.mark.asyncio
async def test_unknown_data_source_fails_fast():
    with pytest.raises(ValueError):
        await load_data_source("unknown", {})


@pytest.mark.asyncio
async def test_registered_data_source_loads():
    async def loader(config):
        return {"items": config["items"]}

    register_data_source("unit_loader", loader)
    assert await load_data_source("unit_loader", {"items": [1]}) == {"items": [1]}
