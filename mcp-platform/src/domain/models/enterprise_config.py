"""企业平台配置 ORM 模型。"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from src.storage.database import Base


class EnterpriseConfig(Base):
    __tablename__ = "enterprise_configs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    corp_id: Mapped[str] = mapped_column(String(128), nullable=False)
    app_type: Mapped[str] = mapped_column(String(16), nullable=False, default="internal")
    app_key: Mapped[str] = mapped_column(String(128), nullable=False)
    agent_id: Mapped[str | None] = mapped_column(String(128))
    default_space_id: Mapped[str | None] = mapped_column(String(128))
    archive_dir_path: Mapped[str] = mapped_column(String(512), nullable=False, default="/mcp-archive")
    scope: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    suite_key: Mapped[str | None] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False
    )

    __table_args__ = (
        Index("ix_enterprise_config_corp_app", "corp_id", "app_type"),
    )