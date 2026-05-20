"""飞书适配器（lark-oapi 协议）。"""
from .auth import FeishuAuthService, register_feishu_token_fetcher
from .document import FeishuDocumentAdapter
from .errors import map_feishu_error
from .report import FeishuReportAdapter
from .robot import FeishuRobotAdapter

__all__ = [
    "FeishuAuthService",
    "register_feishu_token_fetcher",
    "FeishuDocumentAdapter",
    "FeishuReportAdapter",
    "FeishuRobotAdapter",
    "map_feishu_error",
]
