"""ConversationSession / RobotMessage 仓储。"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete, select, update

from src.domain.models.conversation import ConversationSession, FSMState, MessageDirection, RobotMessage
from src.storage.database import session_scope


class ConversationRepository:
    @staticmethod
    def session_id(platform: str, group_id: str, user_id: str) -> str:
        return f"{platform}:{group_id}:{user_id}"

    @staticmethod
    async def get_or_create(
        *, platform: str, corp_id: str, group_id: str, user_id: str
    ) -> ConversationSession:
        sid = ConversationRepository.session_id(platform, group_id, user_id)
        async with session_scope() as session:
            result = await session.execute(
                select(ConversationSession).where(ConversationSession.session_id == sid)
            )
            entity = result.scalar_one_or_none()
            if entity is None:
                entity = ConversationSession(
                    session_id=sid,
                    platform=platform,
                    corp_id=corp_id,
                    group_id=group_id,
                    user_id=user_id,
                    fsm_state=FSMState.IDLE.value,
                    collected_params={},
                    current_turns=0,
                )
                session.add(entity)
            else:
                entity.last_active_at = datetime.now(UTC)
            await session.flush()
            await session.refresh(entity)
        return entity

    @staticmethod
    async def update_state(
        session_id: str,
        *,
        fsm_state: FSMState | None = None,
        current_intent: str | None = None,
        collected_params: dict[str, Any] | None = None,
        increment_turn: bool = False,
        reset_turn: bool = False,
    ) -> None:
        values: dict = {"last_active_at": datetime.now(UTC)}
        if fsm_state is not None:
            values["fsm_state"] = fsm_state.value
        if current_intent is not None:
            values["current_intent"] = current_intent
        if collected_params is not None:
            values["collected_params"] = collected_params
        async with session_scope() as session:
            if increment_turn or reset_turn:
                result = await session.execute(
                    select(ConversationSession).where(ConversationSession.session_id == session_id)
                )
                entity = result.scalar_one_or_none()
                if entity is not None:
                    if reset_turn:
                        entity.current_turns = 0
                    elif increment_turn:
                        entity.current_turns = (entity.current_turns or 0) + 1
                    for k, v in values.items():
                        setattr(entity, k, v)
            else:
                await session.execute(
                    update(ConversationSession)
                    .where(ConversationSession.session_id == session_id)
                    .values(**values)
                )

    @staticmethod
    async def reset_executing_to_idle() -> int:
        """启动时把 executing 状态重置为 idle（FR-C012）。"""
        async with session_scope() as session:
            result = await session.execute(
                update(ConversationSession)
                .where(ConversationSession.fsm_state == FSMState.EXECUTING.value)
                .values(fsm_state=FSMState.IDLE.value, collected_params={}, current_intent=None)
            )
            return result.rowcount or 0

    @staticmethod
    async def append_message(
        *,
        message_id: str,
        session_id: str,
        platform: str,
        corp_id: str,
        group_id: str,
        sender_id: str,
        content: str,
        direction: MessageDirection,
        matched_command: str | None = None,
        execution_result: str | None = None,
        speech_channel: str | None = None,
    ) -> None:
        msg = RobotMessage(
            message_id=message_id,
            session_id=session_id,
            platform=platform,
            corp_id=corp_id,
            group_id=group_id,
            sender_id=sender_id,
            content=content[:4096],
            direction=direction.value,
            matched_command=matched_command,
            execution_result=execution_result,
            speech_channel=speech_channel,
        )
        async with session_scope() as session:
            session.add(msg)

    @staticmethod
    async def query_history(
        *,
        platform: str | None = None,
        corp_id: str,
        group_id: str | None = None,
        user_id: str | None = None,
        limit: int = 50,
    ) -> list[RobotMessage]:
        stmt = select(RobotMessage).where(RobotMessage.corp_id == corp_id)
        if platform:
            stmt = stmt.where(RobotMessage.platform == platform)
        if group_id:
            stmt = stmt.where(RobotMessage.group_id == group_id)
        if user_id:
            stmt = stmt.where(RobotMessage.sender_id == user_id)
        stmt = stmt.order_by(RobotMessage.timestamp.desc()).limit(limit)
        async with session_scope() as session:
            result = await session.execute(stmt)
            return list(result.scalars().all())

    @staticmethod
    async def cleanup(retention_days: int) -> int:
        cutoff = datetime.now(UTC) - timedelta(days=retention_days)
        async with session_scope() as session:
            result = await session.execute(
                delete(ConversationSession).where(ConversationSession.last_active_at < cutoff)
            )
            return result.rowcount or 0
