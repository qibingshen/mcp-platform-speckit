"""内部运维路由：手动触发清理。"""
from __future__ import annotations

from fastapi import APIRouter, Header, HTTPException, Query
from pydantic import BaseModel, Field

from src.container import get_container
from src.domain.schemas.ai_gateway import CapabilityExposure, ClientAccessPolicy
from src.services.ai_gateway.policy_engine import PolicyEngine
from src.storage.ai_client_repository import AIClientRepository
from src.storage.audit_repository import AuditRepository
from src.storage.conversation_repository import ConversationRepository

router = APIRouter(prefix="/internal", tags=["internal"])


class CleanupRequest(BaseModel):
    target: str = Field(pattern="^(audit_log|conversation|all)$")


class PolicyEvaluateRequest(BaseModel):
    client_id: str
    client_type: str
    capability_name: str
    capability_group: str


@router.post("/cleanup")
async def cleanup(req: CleanupRequest, x_api_key: str | None = Header(default=None)) -> dict:
    container = get_container()
    # v1 复用 admin_user_ids 作为内部 API Key 白名单；生产环境可扩展为独立 secret。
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


@router.get("/ai-clients/invocations")
async def ai_client_invocations(
    client_type: str | None = None,
    client_id: str | None = None,
    capability_group: str | None = None,
    status: str | None = None,
    limit: int = Query(default=50, ge=1, le=500),
) -> dict:
    rows = await AIClientRepository().query_invocations(
        client_type=client_type,
        client_id=client_id,
        capability_group=capability_group,
        status=status,
        limit=limit,
    )
    return {
        "items": [
            {
                "invocation_id": row.invocation_id,
                "trace_id": row.trace_id,
                "client_id": row.client_id,
                "client_type": row.client_type,
                "capability_name": row.capability_name,
                "capability_group": row.capability_group,
                "request_status": row.request_status,
                "started_at": row.started_at.isoformat(),
            }
            for row in rows
        ]
    }


@router.get("/ai-clients/statistics")
async def ai_client_statistics(bucket: str = "hour", client_type: str | None = None) -> dict:
    return {"items": await AIClientRepository().query_statistics(bucket=bucket, client_type=client_type)}


@router.post("/ai-clients/policies/evaluate")
async def evaluate_ai_client_policy(req: PolicyEvaluateRequest) -> dict:
    policy = ClientAccessPolicy(
        policy_id="internal_default",
        policy_name="内部默认评估策略",
        applies_to_client_types=[
            "ide_assistant",
            "local_cli",
            "desktop_app",
            "web_agent",
            "automation_agent",
            "unknown",
        ],
        allowed_capability_groups=["document", "report", "robot", "test", "delivery", "swagger", "cli"],
        side_effect_policy="allow",
    )
    decision = PolicyEngine([policy]).evaluate(
        client_id=req.client_id,
        client_type=req.client_type,
        capability=CapabilityExposure(
            capability_name=req.capability_name,
            capability_group=req.capability_group,
            description=req.capability_name,
            input_schema={"type": "object"},
        ),
    )
    return {"allowed": decision.allowed, "policy_id": decision.policy_id, "error_code": decision.error_code}
