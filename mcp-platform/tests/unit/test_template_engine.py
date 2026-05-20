"""单元测试：模板渲染。"""
from __future__ import annotations

from pathlib import Path

from src.services.template_engine import TemplateRenderer


def test_render_daily(tmp_path: Path):
    tmpl_dir = Path(__file__).resolve().parents[2] / "templates"
    r = TemplateRenderer([str(tmpl_dir)], null_placeholder="—")
    out = r.render("daily_report", {"title": "测试日报", "data": {"date": "2026-05-19", "items": ["A", "B"]}})
    assert "测试日报" in out
    assert "2026-05-19" in out
    assert "A" in out


def test_render_null_placeholder():
    tmpl_dir = Path(__file__).resolve().parents[2] / "templates"
    r = TemplateRenderer([str(tmpl_dir)], null_placeholder="N/A")
    out = r.render("weekly_report", {"title": "周报", "data": {}})
    assert "N/A" in out
