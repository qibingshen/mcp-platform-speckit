# 部署说明

## 组件

本项目包含三个入口：

- MCP 核心服务：FastAPI 主进程，暴露 `/mcp/tools/list`、`/mcp/tools/call`、`/mcp/events`。
- Swagger 在线文档服务：可选附属服务，暴露 `/swagger`、`/docs`、`/openapi.json`。
- CLI：本地或全局安装的辅助工具，通过 HTTP 调用核心服务和文档服务。

## 基础部署步骤

```powershell
cd mcp-platform
..\.venv\Scripts\python.exe -m pip install -e .
copy config\config.yaml.example config\config.yaml
alembic upgrade head
..\.venv\Scripts\python.exe -m uvicorn src.main:app --host 0.0.0.0 --port 3000
```

生产环境建议将数据库切换为 PostgreSQL asyncpg，并通过进程管理器或容器平台托管服务。CLI 不需要单独部署服务端，只需能访问核心服务地址。

## 验证

```powershell
mcp-platform --base-url http://127.0.0.1:3000 service status --output json
mcp-platform --base-url http://127.0.0.1:3000 docs status --output json
```

若 Swagger 文档服务未开启，`docs status` 会返回不可达状态；这不影响 MCP 核心服务。
