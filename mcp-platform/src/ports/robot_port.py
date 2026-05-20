"""机器人收发 Port。"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable

from .models import PlatformUserRole, RobotMessageInbound, RobotMessageOutbound

InboundCallback = Callable[[RobotMessageInbound], Awaitable[None]]


class RobotPort(ABC):
    """机器人 Port，覆盖 webhook/长连接/卡片回调。"""

    platform: str

    @abstractmethod
    async def send_message(self, msg: RobotMessageOutbound) -> str:
        """返回平台侧 message_id。"""

    @abstractmethod
    async def get_user_role(
        self, *, corp_id: str, group_id: str, user_id: str
    ) -> PlatformUserRole:
        """查询当前用户在指定群组的角色（用于权限校验）。"""

    @abstractmethod
    def register_inbound_handler(self, handler: InboundCallback) -> None:
        """注册入站消息回调（webhook / 长连接共用）。"""

    @abstractmethod
    async def start(self) -> None:
        """启动长连接/调度（如适用）。"""

    @abstractmethod
    async def stop(self) -> None:
        """优雅停机。"""
