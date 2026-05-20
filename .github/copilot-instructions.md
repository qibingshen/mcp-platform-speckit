# copilot-speckit-dingtalk Development Guidelines

Auto-generated from all feature plans. Last updated: 2026-05-20

## Active Technologies
- Python 3.11+ + FastAPI, Pydantic v2, SQLAlchemy async, MCP HTTP+SSE, Jinja2, APScheduler (001-mcp-core-modules)
- 文档变更不新增存储；现有 SQLite/PostgreSQL + Alembic 保持不变 (001-mcp-core-modules)
- Python 3.11+（asyncio 原生 async/await，充分利用 FastAPI + asyncio SSE） (001-mcp-core-modules)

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
- 001-mcp-core-modules: Added Python 3.11+ + FastAPI, Pydantic v2, SQLAlchemy async, MCP HTTP+SSE, Jinja2, APScheduler
- 001-mcp-core-modules: Added Python 3.11+（asyncio 原生 async/await，充分利用 FastAPI + asyncio SSE）

<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->
