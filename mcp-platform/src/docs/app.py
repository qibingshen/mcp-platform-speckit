from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request

from src.core.errors import install_error_handlers
from src.docs.openapi_builder import build_openapi_document
from src.docs.proxy import proxy_try_it_out
from src.docs.ui import register_swagger_ui_routes


def create_docs_app(
    *,
    enabled: bool = True,
    paths: list[str] | None = None,
    openapi_path: str = "/openapi.json",
    try_it_out_enabled: bool = True,
    core_app: Any | None = None,
    core_mcp_base_url: str = "http://127.0.0.1:3000",
) -> FastAPI:
    app = FastAPI(title="MCP Swagger Docs", docs_url=None, redoc_url=None, openapi_url=None)
    install_error_handlers(app)
    if not enabled:
        return app

    docs_paths = paths or ["/swagger", "/docs"]
    register_swagger_ui_routes(app, paths=docs_paths, openapi_path=openapi_path)

    @app.get(openapi_path)
    async def openapi_json() -> dict[str, Any]:
        return build_openapi_document()

    if try_it_out_enabled:
        @app.post("/swagger/try-it-out")
        async def try_it_out(request: Request, payload: dict[str, Any]) -> dict[str, Any]:
            return await proxy_try_it_out(
                request,
                payload,
                core_app=core_app,
                core_mcp_base_url=core_mcp_base_url,
            )

    return app