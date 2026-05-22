"""依赖容器，避免全局变量，方便单测注入。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.core.auth import TokenCache
from src.core.config import AppConfig
from src.services.document_service import DocumentService
from src.services.registry import AdapterRegistry
from src.services.report_service import ReportService
from src.services.robot_service import RobotService
from src.services.test_service import TestService


@dataclass
class AppContainer:
    config: AppConfig
    token_cache: TokenCache
    registry: AdapterRegistry
    documents: DocumentService
    reports: ReportService
    robots: RobotService
    tests: TestService
    ai_gateway: Any | None = None
    sse_subscribers: list[Any] = field(default_factory=list)


_container: AppContainer | None = None


def set_container(c: AppContainer) -> None:
    global _container
    _container = c


def get_container() -> AppContainer:
    if _container is None:
        raise RuntimeError("AppContainer 未初始化")
    return _container
