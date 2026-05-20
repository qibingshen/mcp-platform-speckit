# 架构说明

本服务采用六边形架构，目标是让上层 MCP 能力完全不感知钉钉、飞书平台差异。

```text
MCP/HTTP Router
      |
   Services
      |
    Ports
      |
  Adapters
      |
   Storage
```

## 分层职责

- `router/`：暴露 MCP HTTP API、SSE、Webhook 和健康检查。
- `services/`：业务用例编排，包含文档服务、报告服务、机器人服务。
- `ports/`：平台无关契约，定义文档、报告、机器人抽象能力。
- `adapters/`：钉钉、飞书、Mock 的具体实现。
- `storage/`：数据库连接、Repository 和 ORM 模型。
- `core/`：配置、鉴权、重试、日志、错误、trace_id。

## 平台适配

`AdapterRegistry` 按 `platform` 返回 `AdapterBundle`。上层服务仅调用 Port 方法，不直接依赖钉钉或飞书 SDK。

## 运行时

- FastAPI 提供 HTTP 与 SSE。
- APScheduler 执行 token 刷新和数据清理。
- SQLAlchemy async 支持 SQLite/PostgreSQL。
- structlog 输出 JSON 日志，并通过 contextvars 传播 trace_id。

## 数据流

1. MCP 客户端调用 `/mcp/tools/call`。
2. Router 校验工具名和必填参数。
3. Service 执行业务编排并调用对应 Port。
4. Adapter 调平台 API 或 Mock。
5. Service 写入 AuditLog/ReportTask/ConversationSession。
6. Router 返回统一 JSON，并通过 SSE 推送异步进度。
