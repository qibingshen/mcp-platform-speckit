"""钉钉机器人适配器。

v1：
- 出站：robot/oapi/robot/send（企业内机器人 webhook）+ 群机器人 webhook。
- 入站：webhook 由 FastAPI Router 接管，调用 register_inbound_handler。
- 角色：通过 OpenAPI user/get_role 查询（受限场景退化为 reader）。
- 长连接（dingtalk_stream）可选启用，v1 主路径走 webhook。
"""
from __future__ import annotations

from datetime import UTC, datetime

import httpx

from src.core.auth import TokenCache, with_retry
from src.core.errors import PlatformAPIError
from src.core.logging import get_logger
from src.domain.ports.models import PlatformUserRole, RobotMessageInbound, RobotMessageOutbound
from src.domain.ports.robot_port import InboundCallback, RobotPort

logger = get_logger("adapter.dingtalk.robot")

_BASE = "https://api.dingtalk.com"


class DingTalkRobotAdapter(RobotPort):
    platform = "dingtalk"

    def __init__(self, token_cache: TokenCache, *, retry_max: int = 3, retry_base_ms: int = 200) -> None:
        self._tokens = token_cache
        self._retry_max = retry_max
        self._retry_base_ms = retry_base_ms
        self._handler: InboundCallback | None = None

    def register_inbound_handler(self, handler: InboundCallback) -> None:
        self._handler = handler

    async def handle_inbound_raw(self, payload: dict, *, corp_id: str, is_external_group: bool = False) -> None:
        if self._handler is None:
            return
        msg = RobotMessageInbound(
            platform="dingtalk",
            corp_id=corp_id,
            group_id=str(payload.get("conversationId", "")),
            sender_id=str(payload.get("senderStaffId") or payload.get("senderId", "")),
            sender_name=payload.get("senderNick"),
            content=str(payload.get("text", {}).get("content", "")).strip(),
            raw_payload=payload,
            is_external_group=is_external_group,
            received_at=datetime.now(UTC),
        )
        await self._handler(msg)

    async def send_message(self, msg: RobotMessageOutbound) -> str:
        token = await self._tokens.get_token("dingtalk", msg.corp_id)
        body: dict = {
            "robotCode": msg.extra.get("robot_code", ""),
            "openConversationId": msg.group_id,
            "msgKey": "sampleText" if msg.message_type == "text" else "sampleMarkdown",
            "msgParam": (
                {"content": msg.content}
                if msg.message_type == "text"
                else {"title": msg.extra.get("title", "通知"), "text": msg.content}
            ),
        }

        @with_retry(max_retries=self._retry_max, base_delay_ms=self._retry_base_ms, retry_on=(httpx.HTTPError,))
        async def _send() -> str:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{_BASE}/v1.0/robot/groupMessages/send",
                    headers={"x-acs-dingtalk-access-token": token, "Content-Type": "application/json"},
                    json=body,
                )
                data = resp.json() if resp.content else {}
                if resp.status_code >= 400 or data.get("code"):
                    raise PlatformAPIError(
                        f"DingTalk send 失败：{data.get('message')}",
                        payload={"code": data.get("code"), "status": resp.status_code},
                    )
                return str(data.get("processQueryKey", ""))

        return await _send()

    async def get_user_role(self, *, corp_id: str, group_id: str, user_id: str) -> PlatformUserRole:
        # 受 OpenAPI 限制；v1 简化：仅依赖 admin_user_ids 白名单（在 service 层处理）
        return PlatformUserRole.READER

    async def start(self) -> None:
        return None

    async def stop(self) -> None:
        return None
