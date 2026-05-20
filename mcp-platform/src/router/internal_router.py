"""内部运维路由：手动触发清理。"""
from __future__ import annotations

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from src.container import get_container
from src.storage.audit_repository import AuditRepository
from src.storage.conversation_repository import ConversationRepository

router = APIRouter(prefix="/internal", tags=["internal"])


class CleanupRequest(BaseModel):
    target: str = Field(pattern="^(audit_log|conversation|all)$")


@router.post("/cleanup")
async def cleanup(req: CleanupRequest, x_api_key: str | None = Header(default=None)) -> dict:
    container = get_container()
    # v1 复用 admin_user_ids 作为内部 API Key 白名单；生产可扩展为独立 secret。
    api_keys = set(container.config.global_settings.admin_user_ids or [])
    if api_keys and x_api_key not in api_keys:
        raise HTTPException(status_code=401, detail="invalid api key")

    cleaned: dict[str, int | None] = {"audit_log": None, "conversation": None}
    if req.target in {"audit_log", "all"}:
        cleaned["audit_log"] = await AuditRepository.cleanup(
            container.config.global_settings.audit_log_retention_days
        )
    if req.target in {"conversation", "all"}:
        cleaned["conversation"] = await ConversationRepository.cleanup(
            container.config.global_settings.conversation_retention_days
        )
    return {"status": "ok", "cleaned": cleaned}
