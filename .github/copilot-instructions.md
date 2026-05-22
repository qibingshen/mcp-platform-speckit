# copilot-speckit-dingtalk Development Guidelines

Auto-generated from all feature plans. Last updated: 2026-05-22

## Active Technologies
- Python 3.11+ + FastAPI、Pydantic v2、SQLAlchemy async、Alembic、httpx、PyYAML、APScheduler、structlog、Jinja2、钉钉官方 SDK、飞书 `lark-oapi`；新增页面自动化建议使用 Python Playwright；大模型调用优先采用通用 OpenAI-compatible HTTP JSON 接口。 (004-smart-test-center)
- 继续使用现有 SQLite/PostgreSQL + SQLAlchemy async + Alembic；新增测试任务、测试结果、AI 分析日志、报告、投递记录、定时计划等专用表。 (004-smart-test-center)
- Python 3.11+（当前项目约束，本地可运行于 Python 3.12） + FastAPI、Pydantic v2、SQLAlchemy async、PyYAML、structlog、uvicorn、现有 MCP 相关依赖 (005-ai-tool-mcp-adapter)
- 继续使用现有 SQLite/PostgreSQL + SQLAlchemy async；新增 AI 客户端会话、调用记录和统计聚合相关表或模型 (005-ai-tool-mcp-adapter)

- Python 3.11+ + FastAPI、Pydantic v2、SQLAlchemy async、Alembic、uvicorn、httpx、PyYAML、python-dotenv、structlog、APScheduler、DingTalk 官方 SDK、Feishu `lark-oapi`；CLI 优先采用 Python 标准库 `argparse`，避免新增运行时依赖 (003-cli-mcp-tools)
- 继续使用现有 SQLite/PostgreSQL + SQLAlchemy async + Alembic；CLI 不新增业务持久化表，仅读写现有 YAML/.env 配置和调用既有服务接口 (003-cli-mcp-tools)
- Python 3.11+ + FastAPI, Pydantic v2, SQLAlchemy async, MCP HTTP+SSE, Jinja2, APScheduler (001-mcp-core-modules)
- 文档变更不新增存储；现有 SQLite/PostgreSQL + Alembic 保持不变 (001-mcp-core-modules)
- Python 3.11+（asyncio 原生 async/await，充分利用 FastAPI + asyncio SSE） (001-mcp-core-modules)
- Python 3.11+（当前项目约束；本地可运行于 Python 3.12） + FastAPI, Pydantic v2, SQLAlchemy async, Alembic, uvicorn, Jinja2, APScheduler, structlog, httpx, DingTalk 官方 SDK, Feishu `lark-oapi`; Swagger UI/OpenAPI 优先复用 FastAPI 内置 OpenAPI 生成能力和 Swagger UI 资源 (003-dual-platform-mcp-swagger)
- 现有 SQLite/PostgreSQL + SQLAlchemy async + Alembic；新增 Swagger 文档不新增业务持久化，仅生成态 OpenAPI 文档和运行时配置 (003-dual-platform-mcp-swagger)

## Project Structure

```text
mcp-platform/
specs/
tests/
```

## Commands

cd mcp-platform; ..\.venv\Scripts\python.exe -m pytest tests; ..\.venv\Scripts\python.exe -m ruff check src tests

## Code Style

Python 3.11+（asyncio 原生 async/await，充分利用 FastAPI + asyncio SSE）: Follow standard conventions

## Recent Changes
- 005-ai-tool-mcp-adapter: Added Python 3.11+（当前项目约束，本地可运行于 Python 3.12） + FastAPI、Pydantic v2、SQLAlchemy async、PyYAML、structlog、uvicorn、现有 MCP 相关依赖
- 004-smart-test-center: Added Python 3.11+ + FastAPI、Pydantic v2、SQLAlchemy async、Alembic、httpx、PyYAML、APScheduler、structlog、Jinja2、钉钉官方 SDK、飞书 `lark-oapi`；新增页面自动化建议使用 Python Playwright；大模型调用优先采用通用 OpenAI-compatible HTTP JSON 接口。

- 003-cli-mcp-tools: Added Python 3.11+ + FastAPI、Pydantic v2、SQLAlchemy async、Alembic、uvicorn、httpx、PyYAML、python-dotenv、structlog、APScheduler、DingTalk 官方 SDK、Feishu `lark-oapi`；CLI 优先采用 Python 标准库 `argparse`，避免新增运行时依赖

<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->
