"""飞书机器人适配器。"""
from __future__ import annotations

from datetime import UTC, datetime

import httpx

from src.core.auth import TokenCache, with_retry
from src.core.errors import PlatformAPIError
from src.core.logging import get_logger
from src.domain.ports.models import PlatformUserRole, RobotMessageInbound, RobotMessageOutbound
from src.domain.ports.robot_port import InboundCallback, RobotPort

logger = get_logger("adapter.feishu.robot")

_BASE = "https://open.feishu.cn"


class FeishuRobotAdapter(RobotPort):
    platform = "feishu"

    def __init__(self, token_cache: TokenCache, *, retry_max: int = 3, retry_base_ms: int = 200) -> None:
        self._tokens = token_cache
        self._retry_max = retry_max
        self._retry_base_ms = retry_base_ms
        self._handler: InboundCallback | None = None

    def register_inbound_handler(self, handler: InboundCallback) -> None:
        self._handler = handler

    async def handle_inbound_raw(self, payload: dict, *, app_id: str, is_external_group: bool = False) -> None:
        if self._handler is None:
            return
        event = payload.get("event", {})
        sender = event.get("sender", {}).get("sender_id", {})
        message = event.get("message", {})
        text_content = ""
        try:
            import json
            text_content = (json.loads(message.get("content") or "{}")).get("text", "")
        except Exception:  # noqa: BLE001
            text_content = str(message.get("content", ""))
        msg = RobotMessageInbound(
            platform="feishu",
            corp_id=app_id,
            group_id=str(message.get("chat_id", "")),
            sender_id=str(sender.get("user_id") or sender.get("open_id", "")),
            sender_name=event.get("sender", {}).get("sender_name"),
            content=text_content.strip(),
            raw_payload=payload,
            is_external_group=is_external_group,
            received_at=datetime.now(UTC),
        )
        await self._handler(msg)

    async def send_message(self, msg: RobotMessageOutbound) -> str:
        token = await self._tokens.get_token("feishu", msg.corp_id)
        receive_id = msg.group_id or (msg.receiver_id or "")
        import json
        default_card = {
            "elements": [],
            "header": {"title": {"tag": "plain_text", "content": msg.content}},
        }
        body: dict = {
            "receive_id": receive_id,
            "msg_type": "text" if msg.message_type == "text" else "interactive",
            "content": json.dumps({"text": msg.content}, ensure_ascii=False)
            if msg.message_type == "text"
            else json.dumps(msg.extra.get("card", default_card), ensure_ascii=False),
        }

        @with_retry(max_retries=self._retry_max, base_delay_ms=self._retry_base_ms, retry_on=(httpx.HTTPError,))
        async def _send() -> str:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{_BASE}/open-apis/im/v1/messages",
                    params={"receive_id_type": "chat_id" if msg.group_id else "open_id"},
                    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=utf-8"},
                    json=body,
                )
                data = resp.json() if resp.content else {}
                if data.get("code") not in (0, None) or resp.status_code >= 400:
                    raise PlatformAPIError(
                        f"Feishu send 失败：{data.get('msg')}",
                        payload={"code": data.get("code"), "status": resp.status_code},
                    )
                return str(data.get("data", {}).get("message_id", ""))

        return await _send()

    async def get_user_role(self, *, corp_id: str, group_id: str, user_id: str) -> PlatformUserRole:
        return PlatformUserRole.READER  # v1 简化
    async def start(self) -> None:
        return None

    async def stop(self) -> None:
        return None
