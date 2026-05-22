"""Adapter Factory：根据平台和配置返回对应 Port 实例。

业务层只调用 Port，不感知平台差异。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from src.adapters.dingtalk import DingTalkDocumentAdapter, DingTalkReportAdapter, DingTalkRobotAdapter
from src.adapters.feishu import FeishuDocumentAdapter, FeishuReportAdapter, FeishuRobotAdapter
from src.adapters.mock import MockDocumentAdapter, MockReportAdapter, MockRobotAdapter
from src.core.auth import TokenCache
from src.core.config import AppConfig
from src.core.errors import InvalidPlatformError, PlatformDisabledError
from src.domain.ports.document_port import DocumentExportPort, DocumentPort
from src.domain.ports.report_port import ReportPort
from src.domain.ports.robot_port import RobotPort

Platform = Literal["dingtalk", "feishu", "mock"]


@dataclass
class AdapterBundle:
    document: DocumentPort
    export: DocumentExportPort
    report: ReportPort
    robot: RobotPort


class AdapterRegistry:
    def __init__(self, app_config: AppConfig, token_cache: TokenCache) -> None:
        self.config = app_config
        self.tokens = token_cache
        self._bundles: dict[Platform, AdapterBundle] = {}

    def _build_dingtalk(self) -> AdapterBundle:
        gs = self.config.global_settings
        dingtalk_config = self.config.dingtalk[0] if self.config.dingtalk else None
        default_workspace_id = None
        if dingtalk_config:
            default_workspace_id = dingtalk_config.default_workspace_id or dingtalk_config.default_space_id
        doc = DingTalkDocumentAdapter(
            self.tokens,
            retry_max=gs.api_retry_max,
            retry_base_ms=gs.api_retry_base_delay_ms,
            default_workspace_id=default_workspace_id or "default",
            default_parent_dentry_uuid=dingtalk_config.default_root_node_id if dingtalk_config else None,
            default_operator_id=dingtalk_config.default_operator_id if dingtalk_config else None,
            default_operator_union_id=dingtalk_config.default_operator_union_id if dingtalk_config else None,
        )
        return AdapterBundle(
            document=doc,
            export=doc,
            report=DingTalkReportAdapter(doc),
            robot=DingTalkRobotAdapter(
                self.tokens,
                retry_max=gs.api_retry_max,
                retry_base_ms=gs.api_retry_base_delay_ms,
            ),
        )

    def _build_feishu(self) -> AdapterBundle:
        gs = self.config.global_settings
        doc = FeishuDocumentAdapter(self.tokens, retry_max=gs.api_retry_max, retry_base_ms=gs.api_retry_base_delay_ms)
        return AdapterBundle(
            document=doc,
            export=doc,
            report=FeishuReportAdapter(doc),
            robot=FeishuRobotAdapter(self.tokens, retry_max=gs.api_retry_max, retry_base_ms=gs.api_retry_base_delay_ms),
        )

    def _build_mock(self) -> AdapterBundle:
        doc = MockDocumentAdapter()
        return AdapterBundle(document=doc, export=doc, report=MockReportAdapter(doc), robot=MockRobotAdapter())

    def get(self, platform: str) -> AdapterBundle:
        if platform not in ("dingtalk", "feishu", "mock"):
            raise InvalidPlatformError(f"非法 platform：{platform}")
        if platform in self._bundles:
            return self._bundles[platform]
        if platform == "dingtalk":
            if not self.config.has_dingtalk:
                raise PlatformDisabledError("钉钉平台未启用（config.yaml 中未配置 dingtalk）")
            bundle = self._build_dingtalk()
        elif platform == "feishu":
            if not self.config.has_feishu:
                raise PlatformDisabledError("飞书平台未启用（config.yaml 中未配置 feishu）")
            bundle = self._build_feishu()
        else:
            bundle = self._build_mock()
        self._bundles[platform] = bundle  # type: ignore[index]
        return bundle

    def active_bundles(self) -> dict[Platform, AdapterBundle]:
        out: dict[Platform, AdapterBundle] = {}
        for p in self.config.active_platforms:
            out[p] = self.get(p)  # type: ignore[index]
        return out
