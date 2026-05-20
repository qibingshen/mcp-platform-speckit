from __future__ import annotations

from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html


def register_swagger_ui_routes(app: FastAPI, *, paths: list[str], openapi_path: str) -> None:
    for path in paths:
        async def swagger_ui(path: str = path):  # noqa: B008
            return get_swagger_ui_html(openapi_url=openapi_path, title="MCP Swagger UI")

        app.add_api_route(path, swagger_ui, methods=["GET"], include_in_schema=False)