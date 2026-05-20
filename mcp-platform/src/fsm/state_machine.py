"""机器人四状态 FSM：idle → collecting_params → confirming → executing。"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

State = Literal["idle", "collecting_params", "confirming", "executing"]


@dataclass
class TransitionResult:
    state: State
    reply: str | None = None
    reset: bool = False
    params: dict[str, Any] = field(default_factory=dict)


class StateMachine:
    def __init__(self, *, max_turns: int = 10, confirming_timeout_sec: int = 180) -> None:
        self.max_turns = max_turns
        self.confirming_timeout = timedelta(seconds=confirming_timeout_sec)

    @staticmethod
    def session_id(platform: str, group_id: str, user_id: str) -> str:
        return f"{platform}:{group_id}:{user_id}"

    def next_state(
        self,
        *,
        state: State,
        message: str,
        turns: int,
        updated_at: datetime | None = None,
        params: dict[str, Any] | None = None,
    ) -> TransitionResult:
        params = dict(params or {})
        now = datetime.now(UTC)
        if turns >= self.max_turns:
            return TransitionResult("idle", "对话轮次已达上限，本次会话已重置", True)
        if state == "confirming" and updated_at and now - updated_at > self.confirming_timeout:
            return TransitionResult("idle", "对话已超时", True)
        text = (message or "").strip().lower()
        if state == "idle":
            return TransitionResult("collecting_params", params=params)
        if state == "collecting_params":
            params["last_input"] = message
            return TransitionResult("confirming", "请确认是否执行？回复 yes/no", params=params)
        if state == "confirming":
            if text in {"yes", "y", "确认", "是"}:
                return TransitionResult("executing", params=params)
            if text in {"no", "n", "取消", "否"}:
                return TransitionResult("idle", "已取消", True)
            return TransitionResult("confirming", "请回复 yes/no 完成确认", params=params)
        return TransitionResult("idle", reset=True)
