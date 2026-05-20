"""报告模板引擎（Jinja2 + 数据源插件）。

设计要点：
- 使用 ChainableUndefined（避免 data.foo 链式访问时立即抛错），结合 safe_value filter 输出占位符。
- 模板按 template_id → 文件名 映射，未知 template_id 视为直接文件名兜底。
"""
from __future__ import annotations

from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

import yaml
from jinja2 import ChainableUndefined, Environment, FileSystemLoader, select_autoescape

from src.core.config import GlobalSettings

# 内置预设模板：日报、周报、会议纪要（FR-B 简易报告生成）
BUILTIN_TEMPLATES: dict[str, str] = {
    "daily_report": "daily_report.md.j2",
    "weekly_report": "weekly_report.md.j2",
    "meeting_notes": "meeting_notes.md.j2",
}

YAML_TEMPLATES: dict[str, str] = {
    "tpl_daily": "tpl_daily.yaml",
    "tpl_project": "tpl_project.yaml",
    "tpl_stats": "tpl_stats.yaml",
}


class TemplateRenderer:
    def __init__(
        self,
        template_dirs: list[str],
        null_placeholder: str = "—",
        pagination_row_limit: int = 200,
    ) -> None:
        self.template_dirs = [Path(d) for d in template_dirs]
        self.null_placeholder = null_placeholder
        self.pagination_row_limit = pagination_row_limit
        self.env = Environment(
            loader=FileSystemLoader(template_dirs),
            autoescape=select_autoescape(enabled_extensions=("html",), default=False),
            undefined=ChainableUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self.env.filters["safe_value"] = self._safe_value

    def _safe_value(self, v: Any) -> Any:
        # 包含 Undefined 实例的判定
        try:
            if v is None or v == "" or (hasattr(v, "_undefined_name") and not v):
                return self.null_placeholder
        except Exception:  # noqa: BLE001
            return self.null_placeholder
        return v

    def render(self, template_id: str, context: dict[str, Any]) -> str:
        if template_id in YAML_TEMPLATES or template_id.endswith(('.yaml', '.yml')):
            return self._render_yaml_template(template_id, context)
        template_file = BUILTIN_TEMPLATES.get(template_id, template_id)
        return self.env.get_template(template_file).render(**context)

    def _find_template_file(self, template_id: str) -> Path:
        name = YAML_TEMPLATES.get(template_id, template_id)
        for base in self.template_dirs:
            candidate = base / name
            if candidate.exists():
                return candidate
        raise FileNotFoundError(f"未找到模板文件：{name}")

    def _render_yaml_template(self, template_id: str, context: dict[str, Any]) -> str:
        template_path = self._find_template_file(template_id)
        spec = yaml.safe_load(template_path.read_text(encoding="utf-8")) or {}
        data = dict(context.get("data") or {})
        metadata = dict(context.get("metadata") or {})
        title = context.get("title") or self._format_text(spec.get("display_name", template_id), data, metadata)
        parts = [f"# {self._safe_value(title)}", ""]
        rows_per_page = int(spec.get("pagination", {}).get("rows_per_page") or self.pagination_row_limit)
        rows_per_page = min(rows_per_page, self.pagination_row_limit)

        for section in spec.get("sections", []):
            parts.extend(self._render_section(section, data, metadata, rows_per_page))
        return "\n".join(parts).rstrip() + "\n"

    def _format_text(self, text: str, data: dict[str, Any], metadata: dict[str, Any]) -> str:
        values = {**data, **metadata}
        safe_values = {key: self._safe_value(value) for key, value in values.items()}
        try:
            return text.format(**safe_values)
        except KeyError:
            return text

    def _render_section(
        self,
        section: dict[str, Any],
        data: dict[str, Any],
        metadata: dict[str, Any],
        rows_per_page: int,
    ) -> list[str]:
        section_type = section.get("type")
        if section_type == "heading":
            level = int(section.get("level", 2))
            return ["", f"{'#' * level} {section.get('text', '')}", ""]
        if section_type == "paragraph":
            raw = section.get("text") if "text" in section else data.get(section.get("field", ""))
            return [self._format_text(str(self._safe_value(raw)), data, metadata), ""]
        if section_type == "list":
            items = data.get(section.get("field", "")) or []
            if not items:
                return [f"- {self.null_placeholder}", ""]
            return [*[f"- {self._safe_value(item)}" for item in items], ""]
        if section_type == "table":
            rows = data.get(section.get("field", "")) or []
            columns = section.get("columns") or data.get(section.get("columns_field", "")) or []
            if not rows:
                return [self._render_table(columns, []), ""]
            if section.get("paginated"):
                output: list[str] = []
                for page_index, start in enumerate(range(0, len(rows), rows_per_page), start=1):
                    output.extend([f"### 第 {page_index} 页", ""])
                    output.extend([self._render_table(columns, rows[start:start + rows_per_page]), ""])
                return output
            return [self._render_table(columns, rows), ""]
        return []

    def _render_table(self, columns: list[str], rows: list[Any]) -> str:
        if not columns and rows and isinstance(rows[0], dict):
            columns = list(rows[0].keys())
        if not columns:
            return self.null_placeholder
        lines = [
            "| " + " | ".join(columns) + " |",
            "| " + " | ".join("---" for _ in columns) + " |",
        ]
        for row in rows:
            values = [row.get(column, "") for column in columns] if isinstance(row, dict) else list(row)[:len(columns)]
            lines.append("| " + " | ".join(str(self._safe_value(value)) for value in values) + " |")
        if not rows:
            lines.append("| " + " | ".join(self.null_placeholder for _ in columns) + " |")
        return "\n".join(lines)


# 数据源插件注册表（实际实现见 src/data_sources/）
DataSourceLoader = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]
_REGISTRY: dict[str, DataSourceLoader] = {}


def register_data_source(name: str, loader: DataSourceLoader) -> None:
    _REGISTRY[name] = loader


async def load_data_source(data_source_type: str, config: dict[str, Any]) -> dict[str, Any]:
    if data_source_type in _REGISTRY:
        return await _REGISTRY[data_source_type](config)
    raise ValueError(f"未知数据源类型：{data_source_type}")


def configure_from_settings(gs: GlobalSettings, template_dirs: list[str]) -> TemplateRenderer:
    return TemplateRenderer(
        template_dirs=template_dirs,
        null_placeholder=gs.null_placeholder,
        pagination_row_limit=gs.pagination_row_limit,
    )
