"""服务入口：FastAPI + lifespan，绑定路由与后台任务。

启动顺序：
1. configure_logging（structlog JSON）
2. load_config（YAML + env 覆盖，失败 sys.exit(2)）
3. init_engine + create_all（首次本地启动）
4. TokenCache + 注册各平台 fetcher
5. AdapterRegistry + Services 装配
6. APScheduler：Token 100min 刷新 + 数据清理 cron
7. 启动扫描：reset_processing_to_failed / reset_executing_to_idle（FR-C012）
8. 注册路由 + error handlers
9. uvicorn serve

关停顺序（graceful_shutdown_timeout_sec）：
- 停 scheduler → 通知 robots stop → dispose engine
"""

from __future__ import annotations

import asyncio
import os
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from dotenv import load_dotenv
from fastapi import FastAPI

from src.adapters.dingtalk import register_dingtalk_token_fetcher
from src.adapters.feishu import register_feishu_token_fetcher
from src.container import AppContainer, set_container
from src.core.auth import TokenCache
from src.core.config import load_ai_gateway_config, load_config
from src.core.errors import install_error_handlers
from src.core.logging import configure_logging, get_logger
from src.data_sources import register_builtin_data_sources
from src.docs.app import create_docs_app
from src.router.health_router import router as health_router
from src.router.internal_router import router as internal_router
from src.router.mcp_router import TOOLS, broadcast_sse
from src.router.mcp_router import router as mcp_router
from src.router.test_router import router as test_router
from src.router.webhook_router import router as webhook_router
from src.services.ai_gateway.gateway import AIGateway
from src.services.document_service import DocumentService
from src.services.llm_service import LLMService
from src.services.registry import AdapterRegistry
from src.services.report_service import ReportService
from src.services.robot_service import RobotService
from src.services.template_engine import TemplateRenderer
from src.services.test_report_service import TestReportService
from src.services.test_service import TestService
from src.storage.audit_repository import AuditRepository
from src.storage.conversation_repository import ConversationRepository
from src.storage.database import create_all, dispose, get_sessionmaker, init_engine
from src.storage.task_repository import TaskRepository
from src.storage.test_repository import TestRepository

logger = get_logger("main")
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _resolve_project_path(path: str | None, default_relative: str) -> str:
    candidate = Path(path) if path else PROJECT_ROOT / default_relative
    if not candidate.is_absolute():
        candidate = PROJECT_ROOT / candidate
    return str(candidate)


def _resolve_template_dirs() -> list[str]:
    return [str(PROJECT_ROOT / "templates"), str(PROJECT_ROOT / "config" / "templates")]


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- 启动 ---
    load_dotenv(PROJECT_ROOT / ".env", override=False)
    cfg_path = _resolve_project_path(
        os.environ.get("MCP_CONFIG") or os.environ.get("MCP_CONFIG_PATH"),
        "config/config.yaml",
    )
    arc_path = _resolve_project_path(
        os.environ.get("MCP_ARCHIVE_CONFIG") or os.environ.get("MCP_ARCHIVE_CONFIG_PATH"),
        "config/archive.yml",
    )
    config = load_config(cfg_path, arc_path)
    configure_logging(config.global_settings.log_level)
    logger.info("startup_config_loaded", platforms=config.active_platforms)

    db_url = os.environ.get("DATABASE_URL", f"sqlite+aiosqlite:///{PROJECT_ROOT / 'mcp.db'}")
    init_engine(db_url)
    await create_all()

    token_cache = TokenCache()
    if config.has_dingtalk:
        register_dingtalk_token_fetcher(token_cache, config)
    if config.has_feishu:
        register_feishu_token_fetcher(token_cache, config)

    register_builtin_data_sources()

    registry = AdapterRegistry(config, token_cache)
    renderer = TemplateRenderer(
        template_dirs=_resolve_template_dirs(),
        null_placeholder=config.global_settings.null_placeholder,
    )
    report_service = ReportService(
        registry,
        renderer,
        async_timeout_sec=config.global_settings.report_async_timeout_sec,
    )

    # SSE 桥：报告进度广播
    async def _on_report_event(task_id: str, event: str, payload: dict) -> None:
        await broadcast_sse(f"report.{event}", {"task_id": task_id, **payload})

    report_service.subscribe(_on_report_event)

    robot_service = RobotService(registry, report_service, config.global_settings)

    # 注入入站回调（webhook 调用 adapter.handle_inbound_raw → 在 raw 内构造 inbound msg → 调用 handler）
    for platform in config.active_platforms:
        bundle = registry.get(platform)
        bundle.robot.register_inbound_handler(robot_service.on_inbound)

    document_service = DocumentService(registry)
    test_report_service = TestReportService(robot_service=robot_service, document_service=document_service)
    test_service = TestService(
        repository=TestRepository(get_sessionmaker()),
        llm_service=LLMService(
            api_url=config.global_settings.llm_api_url,
            api_key=config.global_settings.llm_api_key,
            model=config.global_settings.llm_model,
            provider=config.global_settings.llm_provider,
            fallback_enabled=config.global_settings.llm_fallback_enabled,
        ),
        report_service=test_report_service,
    )

    container = AppContainer(
        config=config,
        token_cache=token_cache,
        registry=registry,
        documents=document_service,
        reports=report_service,
        robots=robot_service,
        tests=test_service,
        ai_gateway=AIGateway(TOOLS, load_ai_gateway_config()),
    )
    set_container(container)

    # APScheduler：Token 刷新（100 min） + 数据清理（cron）
    scheduler = AsyncIOScheduler()
    scheduler.add_job(token_cache.refresh_all, "interval", minutes=100, id="token_refresh")
    if config.global_settings.data_cleanup_enabled:
        scheduler.add_job(
            _cleanup_job,
            CronTrigger.from_crontab(config.global_settings.data_cleanup_cron),
            args=[config.global_settings.audit_log_retention_days, config.global_settings.conversation_retention_days],
            id="data_cleanup",
        )
    scheduler.start()
    app.state.scheduler = scheduler

    docs_server: uvicorn.Server | None = None
    docs_task: asyncio.Task | None = None
    if config.global_settings.swagger_docs_effective_enabled:
        docs_server, docs_task = _start_docs_server(config.global_settings)
        app.state.swagger_docs_server = docs_server
        app.state.swagger_docs_task = docs_task

    # 启动扫描（FR-C012：服务重启后悬挂状态恢复）
    reset_tasks = await TaskRepository.reset_processing_to_failed(reason="service_restart")
    reset_sessions = await ConversationRepository.reset_executing_to_idle()
    logger.info("startup_state_reset", tasks=reset_tasks, sessions=reset_sessions)

    # 启动机器人长连接（v1：mock/dingtalk/feishu 默认 webhook，长连接由 adapter.start 自定义）
    for platform in config.active_platforms:
        try:
            await registry.get(platform).robot.start()
        except Exception as exc:  # noqa: BLE001
            logger.warning("robot_start_failed", platform=platform, error=str(exc))

    logger.info("startup_completed")
    try:
        yield
    finally:
        # --- 关停 ---
        logger.info("shutdown_initiated")
        await broadcast_sse("server_shutdown", {"reason": "graceful_shutdown"})
        scheduler.shutdown(wait=False)
        if docs_server is not None:
            docs_server.should_exit = True
        if docs_task is not None:
            try:
                await asyncio.wait_for(
                    docs_task,
                    timeout=config.global_settings.graceful_shutdown_timeout_sec,
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning("swagger_docs_stop_failed", error=str(exc))
        for platform in config.active_platforms:
            try:
                await asyncio.wait_for(
                    registry.get(platform).robot.stop(),
                    timeout=config.global_settings.graceful_shutdown_timeout_sec,
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning("robot_stop_failed", platform=platform, error=str(exc))
        await dispose()
        logger.info("shutdown_completed")


async def _cleanup_job(audit_days: int, conv_days: int) -> None:
    await AuditRepository.cleanup(audit_days)
    await ConversationRepository.cleanup(conv_days)


def _start_docs_server(settings) -> tuple[uvicorn.Server, asyncio.Task]:
    docs_app = create_docs_app(
        enabled=True,
        paths=settings.swagger_docs_paths,
        openapi_path=settings.swagger_docs_openapi_path,
        try_it_out_enabled=settings.swagger_docs_try_it_out_enabled,
        core_mcp_base_url=settings.core_mcp_base_url,
    )
    uvicorn_config = uvicorn.Config(
        docs_app,
        host=settings.swagger_docs_host,
        port=settings.swagger_docs_port,
        log_level="info",
        lifespan="off",
    )
    server = uvicorn.Server(uvicorn_config)

    async def _serve_docs() -> None:
        try:
            await server.serve()
        except OSError as exc:
            logger.warning(
                "swagger_docs_start_failed",
                host=settings.swagger_docs_host,
                port=settings.swagger_docs_port,
                error=str(exc),
            )

    task = asyncio.create_task(_serve_docs(), name="swagger-docs-server")
    logger.info(
        "swagger_docs_starting",
        host=settings.swagger_docs_host,
        port=settings.swagger_docs_port,
        paths=settings.swagger_docs_paths,
    )
    return server, task


def create_app() -> FastAPI:
    app = FastAPI(
        title="MCP 钉钉/飞书双平台服务",
        description="统一 MCP 接口，封装钉钉与飞书文档/报告/机器人能力",
        version="0.1.0",
        lifespan=lifespan,
    )
    install_error_handlers(app)
    app.include_router(health_router)
    app.include_router(internal_router)
    app.include_router(mcp_router)
    app.include_router(test_router)
    app.include_router(webhook_router)
    return app


app = create_app()


if __name__ == "__main__":
    uvicorn.run(
        "src.main:app",
        host=os.environ.get("HOST", "0.0.0.0"),  # noqa: S104
        port=int(os.environ.get("PORT", "3000")),
        reload=False,
    )
