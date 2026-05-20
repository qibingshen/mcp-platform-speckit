"""数据源插件：将各种来源转换为字典供模板渲染。"""
from __future__ import annotations

from src.services.template_engine import register_data_source

from .dingtalk_form_source import load_dingtalk_form
from .http_api_source import load_http_json
from .local_file_source import load_local_file
from .manual_source import load_manual


def register_builtin_data_sources() -> None:
    register_data_source("manual", load_manual)
    register_data_source("http_json", load_http_json)
    register_data_source("local_file", load_local_file)
    register_data_source("dingtalk_form", load_dingtalk_form)


__all__ = ["register_builtin_data_sources"]
