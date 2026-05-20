# copilot-speckit-dingtalk Development Guidelines

Auto-generated from all feature plans. Last updated: 2026-05-20

## Active Technologies

- Python 3.11+ + FastAPI, Pydantic v2, SQLAlchemy async, MCP HTTP+SSE, Jinja2, APScheduler (001-mcp-core-modules)
- 文档变更不新增存储；现有 SQLite/PostgreSQL + Alembic 保持不变 (001-mcp-core-modules)
- Python 3.11+（asyncio 原生 async/await，充分利用 FastAPI + asyncio SSE） (001-mcp-core-modules)
- Python 3.11+（当前项目约束；本地可运行于 Python 3.12） + FastAPI, Pydantic v2, SQLAlchemy async, Alembic, uvicorn, Jinja2, APScheduler, structlog, httpx, DingTalk 官方 SDK, Feishu `lark-oapi`; Swagger UI/OpenAPI 优先复用 FastAPI 内置 OpenAPI 生成能力和 Swagger UI 资源 (003-dual-platform-mcp-swagger)
- 现有 SQLite/PostgreSQL + SQLAlchemy async + Alembic；新增 Swagger 文档不新增业务持久化，仅生成态 OpenAPI 文档和运行时配置 (003-dual-platform-mcp-swagger)

## Project Structure

```text
backend/
frontend/
tests/
```

## Commands

cd src; pytest; ruff check .

## Code Style

Python 3.11+（asyncio 原生 async/await，充分利用 FastAPI + asyncio SSE）: Follow standard conventions

## Recent Changes

- 003-dual-platform-mcp-swagger: Added Python 3.11+（当前项目约束；本地可运行于 Python 3.12） + FastAPI, Pydantic v2, SQLAlchemy async, Alembic, uvicorn, Jinja2, APScheduler, structlog, httpx, DingTalk 官方 SDK, Feishu `lark-oapi`; Swagger UI/OpenAPI 优先复用 FastAPI 内置 OpenAPI 生成能力和 Swagger UI 资源
- 001-mcp-core-modules: Added Python 3.11+ + FastAPI, Pydantic v2, SQLAlchemy async, MCP HTTP+SSE, Jinja2, APScheduler
- 001-mcp-core-modules: Added Python 3.11+（asyncio 原生 async/await，充分利用 FastAPI + asyncio SSE）

<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->
