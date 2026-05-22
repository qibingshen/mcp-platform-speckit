"""Mock 机器人适配器。"""
from __future__ import annotations

import uuid

from src.domain.ports.models import PlatformUserRole, RobotMessageInbound, RobotMessageOutbound
from src.domain.ports.robot_port import InboundCallback, RobotPort


class MockRobotAdapter(RobotPort):
    platform = "mock"

    def __init__(self) -> None:
        self.sent: list[RobotMessageOutbound] = []
        self._handler: InboundCallback | None = None
        self._roles: dict[tuple[str, str, str], PlatformUserRole] = {}

    async def send_message(self, msg: RobotMessageOutbound) -> str:
        self.sent.append(msg)
        return uuid.uuid4().hex

    async def get_user_role(self, *, corp_id: str, group_id: str, user_id: str) -> PlatformUserRole:
        return self._roles.get((corp_id, group_id, user_id), PlatformUserRole.READER)

    def set_role(self, corp_id: str, group_id: str, user_id: str, role: PlatformUserRole) -> None:
        self._roles[(corp_id, group_id, user_id)] = role

    def register_inbound_handler(self, handler: InboundCallback) -> None:
        self._handler = handler

    async def simulate_inbound(self, msg: RobotMessageInbound) -> None:
        if self._handler is not None:
            await self._handler(msg)

    async def start(self) -> None:
        return None

    async def stop(self) -> None:
        return None
