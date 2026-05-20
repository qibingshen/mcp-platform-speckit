"""Mock 适配器：用于本地开发 + 契约测试 + 演示。"""
from .document import MockDocumentAdapter
from .report import MockReportAdapter
from .robot import MockRobotAdapter

__all__ = ["MockDocumentAdapter", "MockReportAdapter", "MockRobotAdapter"]
