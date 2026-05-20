"""Port 共享 DTO（平台无关）。"""
from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class PlatformUserRole(StrEnum):
    ADMIN = "admin"
    OPERATOR = "operator"
    READER = "reader"


# ---------- 文档 DTO ----------
class DocumentInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    doc_id: str
    title: str
    url: str
    dir_path: str
    created_at: datetime | None = None


class DocumentCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    platform: Literal["dingtalk", "feishu"]
    corp_id: str
    title: str
    dir_path: str | None = None
    initial_content: str | None = None
    template_id: str | None = None
    operator_id: str | None = None


class DocumentEditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    platform: Literal["dingtalk", "feishu"]
    corp_id: str
    doc_id: str
    edits: list[dict[str, Any]]
    operator_id: str | None = None


class DocumentInsertTableRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    platform: Literal["dingtalk", "feishu"]
    corp_id: str
    doc_id: str
    rows: list[list[Any]]
    columns: list[str] | None = None
    insert_at: str | None = None
    operator_id: str | None = None


class DocumentPermissionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    platform: Literal["dingtalk", "feishu"]
    corp_id: str
    doc_id: str
    member_id: str
    member_type: Literal["user", "department", "all"] = "user"
    role: Literal["reader", "editor", "owner"] = "reader"
    operator_id: str | None = None


class DocumentMoveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    platform: Literal["dingtalk", "feishu"]
    corp_id: str
    doc_id: str
    target_dir_path: str
    operator_id: str | None = None


class DocumentExportResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    doc_id: str
    format: Literal["pdf", "word", "markdown"] = "pdf"
    download_url: str
    size_bytes: int = 0
    expires_at: datetime | None = None


# ---------- 机器人 DTO ----------
class RobotMessageOutbound(BaseModel):
    model_config = ConfigDict(extra="forbid")
    platform: Literal["dingtalk", "feishu"]
    corp_id: str
    group_id: str
    receiver_id: str | None = None  # 单聊
    content: str
    message_type: Literal["text", "markdown", "card"] = "text"
    speech_channel: Literal["internal", "external"] = "internal"
    extra: dict[str, Any] = Field(default_factory=dict)


class RobotMessageInbound(BaseModel):
    model_config = ConfigDict(extra="forbid")
    platform: Literal["dingtalk", "feishu"]
    corp_id: str
    group_id: str
    sender_id: str
    sender_name: str | None = None
    content: str
    raw_payload: dict[str, Any] = Field(default_factory=dict)
    is_external_group: bool = False
    received_at: datetime
