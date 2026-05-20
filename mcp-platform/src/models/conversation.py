"""会话与机器人消息 ORM 模型。"""
from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.storage.database import Base


class FSMState(StrEnum):
    IDLE = "idle"
    COLLECTING_PARAMS = "collecting_params"
    CONFIRMING = "confirming"
    EXECUTING = "executing"


class MessageDirection(StrEnum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class ConversationSession(Base):
    __tablename__ = "conversation_sessions"

    session_id: Mapped[str] = mapped_column(String(256), primary_key=True)
    platform: Mapped[str] = mapped_column(String(16), nullable=False)
    corp_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    group_id: Mapped[str] = mapped_column(String(128), nullable=False)
    user_id: Mapped[str] = mapped_column(String(128), nullable=False)
    current_intent: Mapped[str | None] = mapped_column(String(64))
    fsm_state: Mapped[str] = mapped_column(String(32), default=FSMState.IDLE.value, nullable=False, index=True)
    collected_params: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    current_turns: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    last_active_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False, index=True
    )

    __table_args__ = (
        Index("ix_session_corp_active", "corp_id", "last_active_at"),
    )


class RobotMessage(Base):
    __tablename__ = "robot_messages"

    message_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    session_id: Mapped[str] = mapped_column(
        String(256), ForeignKey("conversation_sessions.session_id", ondelete="CASCADE"), index=True
    )
    platform: Mapped[str] = mapped_column(String(16), nullable=False)
    corp_id: Mapped[str] = mapped_column(String(128), nullable=False)
    group_id: Mapped[str] = mapped_column(String(128), nullable=False)
    sender_id: Mapped[str] = mapped_column(String(128), nullable=False)
    content: Mapped[str] = mapped_column(String(4096), default="", nullable=False)
    direction: Mapped[str] = mapped_column(String(16), nullable=False)
    matched_command: Mapped[str | None] = mapped_column(String(64))
    execution_result: Mapped[str | None] = mapped_column(String(512))
    speech_channel: Mapped[str | None] = mapped_column(String(16))
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False, index=True
    )

    __table_args__ = (
        Index("ix_msg_session_time", "session_id", "timestamp"),
        Index("ix_msg_corp_time", "corp_id", "timestamp"),
    )
