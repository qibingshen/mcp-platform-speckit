"""钉钉平台适配器（基于 alibabacloud-dingtalk + dingtalk-stream）。

设计：
- 所有钉钉 OpenAPI 错误（subCode/code）由 _map_dingtalk_error 转为统一 MCPError。
- 不直接处理 access_token，调用 token_cache.get_token("dingtalk", corp_id)。
- 失败操作走 with_retry 装饰器（max_retries / base_delay_ms 由 GlobalSettings 注入）。
"""
from .auth import DingTalkAuthService, register_dingtalk_token_fetcher
from .document import DingTalkDocumentAdapter
from .errors import map_dingtalk_error
from .report import DingTalkReportAdapter
from .robot import DingTalkRobotAdapter

__all__ = [
    "DingTalkAuthService",
    "register_dingtalk_token_fetcher",
    "DingTalkDocumentAdapter",
    "DingTalkReportAdapter",
    "DingTalkRobotAdapter",
    "map_dingtalk_error",
]
