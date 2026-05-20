"""dingtalk_form 数据源骨架：通过钉钉表单 API 拉取提交记录。

v1 实现：仅做 schema 校验 + httpx 调用占位；真实接入由部署方根据
具体 form_id/token 接入策略完成。
"""
from __future__ import annotations

from typing import Any

from src.core.errors import MCPError


async def load_dingtalk_form(config: dict[str, Any]) -> dict[str, Any]:
    form_id = config.get("form_id")
    if not form_id:
        raise MCPError("dingtalk_form 必须提供 form_id", payload={"field": "form_id"})
    # 由于钉钉表单 API 需要业务侧 access_token + 表单实例，v1 留空挂载点。
    # 接入方可在此处使用 src.core.auth.TokenCache 取 token，按需扩展。
    return {
        "form_id": form_id,
        "items": config.get("preset_items", []),
        "_note": "dingtalk_form 数据源 v1 仅返回 preset_items，等待业务接入定制",
    }
