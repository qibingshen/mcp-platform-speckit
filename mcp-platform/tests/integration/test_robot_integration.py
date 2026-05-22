"""机器人服务集成测试：权限识别、外部话术和发送 SLO。"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.core.config import GlobalSettings
from src.domain.ports.models import PlatformUserRole, RobotMessageInbound
from src.services.robot_service import RobotService


class _Robot:
    async def get_user_role(self, *, corp_id: str, group_id: str, user_id: str) -> PlatformUserRole:
        return PlatformUserRole.OPERATOR


class _Registry:
    def get(self, platform: str):
        return SimpleNamespace(robot=_Robot())


def _message(sender_id: str = "user") -> RobotMessageInbound:
    return RobotMessageInbound(
        platform="dingtalk",
        corp_id="corp",
        group_id="group",
        sender_id=sender_id,
        content="/help",
        received_at=__import__("datetime").datetime.now(__import__("datetime").UTC),
    )


@pytest.mark.asyncio
async def test_admin_whitelist_overrides_platform_role():
    svc = RobotService(_Registry(), SimpleNamespace(), GlobalSettings(admin_user_ids=["admin"]))
    assert await svc.get_user_role(_message("admin")) is PlatformUserRole.ADMIN
    assert await svc.get_user_role(_message("normal")) is PlatformUserRole.OPERATOR


@pytest.mark.asyncio
async def test_empty_admin_whitelist_means_no_admin():
    svc = RobotService(_Registry(), SimpleNamespace(), GlobalSettings(admin_user_ids=[]))
    assert await svc.get_user_role(_message("admin")) is PlatformUserRole.READER


def test_external_speech_sanitizes_internal_links_and_employee_ids():
    svc = RobotService(_Registry(), SimpleNamespace(), GlobalSettings())
    text = svc._sanitize_external("见 https://alidoc.aliyun.com/doc/1 dingtalk://x emp123456 task_id=abcdef1234567890")
    assert "https://alidoc.aliyun.com/" not in text
    assert "dingtalk://" not in text
    assert "emp123456" not in text
    assert "task_id=***" in text