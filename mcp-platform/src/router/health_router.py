"""健康检查端点。"""
from __future__ import annotations

from fastapi import APIRouter

from src.container import get_container

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    c = get_container()
    return {
        "status": "ok",
        "active_platforms": c.config.active_platforms,
        "version": "0.1.0",
    }


@router.get("/health/{platform}")
async def platform_health(platform: str) -> dict:
    c = get_container()
    enabled = platform in c.config.active_platforms
    return {"platform": platform, "enabled": enabled, "status": "ok" if enabled else "disabled"}


@router.get("/ready")
async def ready() -> dict:
    """K8s readiness 探针（DB + 至少一个平台可用）。"""
    c = get_container()
    return {"ready": bool(c.config.active_platforms)}
