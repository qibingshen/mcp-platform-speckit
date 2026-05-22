# 多平台 MCP 中控服务（钉钉 + 飞书）

面向企业内部自动化场景的双平台 MCP 服务。服务以统一抽象屏蔽钉钉、飞书差异，上层 MCP 调用无需感知具体平台 SDK，当前核心能力覆盖文档基础操作、标准化报告生成、机器人基础收发。

新增通用 AI 工具适配网关后，服务可作为标准 MCP 服务端被 IDE 助手、本地 CLI Agent、桌面 AI 客户端、网页端 Agent 和自动化工程 Agent 接入。协议差异、字段别名、权限管控、限流、来源审计和统计均在 `services/ai_gateway/` 层处理，原文档、报告、机器人、自动化测试业务服务保持不变。

## 架构

代码遵循六边形分层：

```text
tools/router -> services -> ports -> adapters -> storage
```

- `router/`：HTTP MCP Tool、SSE、Webhook、Health 路由。
- `services/`：文档、报告、机器人业务编排。
- `ports/`：Document/Report/Robot 抽象接口和 DTO。
- `adapters/`：钉钉、飞书、Mock 平台实现。
- `storage/`：SQLAlchemy async 存储层，包含审计、报告任务、会话消息。
- `data_sources/`：报告数据源插件，内置 `manual`、`http_json`、`local_file`、`dingtalk_form`。

## 快速启动

```powershell
cd mcp-platform
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
copy .env.example .env
copy config\config.yaml.example config\config.yaml
alembic upgrade head
uvicorn src.main:app --host 0.0.0.0 --port 3000
```

健康检查：

```powershell
Invoke-RestMethod http://127.0.0.1:3000/health
Invoke-RestMethod http://127.0.0.1:3000/ready
```

Swagger 在线文档为独立附属服务，默认关闭。开发联调时在 `config/config.yaml` 的 `global_settings` 中开启：

```yaml
global_settings:
  swagger_docs_enabled: true
  swagger_docs_host: 127.0.0.1
  swagger_docs_port: 8080
  swagger_docs_paths:
    - /swagger
    - /docs
  swagger_docs_openapi_path: /openapi.json
  swagger_docs_try_it_out_enabled: true
  swagger_docs_environment_policy: manual
  core_mcp_base_url: http://127.0.0.1:3000
```

启动后可访问：

```text
http://127.0.0.1:8080/swagger
http://127.0.0.1:8080/docs
http://127.0.0.1:8080/openapi.json
```

生产环境建议保持 `swagger_docs_enabled: false` 或 `swagger_docs_environment_policy: production`。Swagger Try it out 会代理到标准 `/mcp/tools/call`，不会绕过鉴权、权限、审计日志、trace_id 或平台路由。

CLI 命令行工具可作为本地运维、配置和业务调用入口；业务命令仍统一调用 `/mcp/tools/call`，不会绕过 MCP 主链路：

```powershell
pip install -e .
mcp-platform service status --output json
mcp-platform docs enable --config config/config.yaml
mcp-platform document create --platform dingtalk --corp-id corpDemo --title 示例文档
```

飞书业务命令在单应用配置下可以省略 `--corp-id`；CLI 会自动读取配置中的 `feishu_app_id` 并补到 MCP 调用参数中。多个飞书应用并存时需要显式传 `--corp-id`。

完整 CLI 使用说明见 [docs/cli.md](docs/cli.md)。部署、安全和运维说明分别见 [docs/deployment.md](docs/deployment.md)、[docs/security.md](docs/security.md) 和 [docs/operations.md](docs/operations.md)。

Docker 启动：

```powershell
docker compose up --build
```

## 环境变量

核心变量可放在 `.env` 或进程环境中：

| 变量 | 说明 |
|---|---|
| `MCP_CONFIG` | 主配置文件路径，默认 `config/config.yaml` |
| `MCP_ARCHIVE_CONFIG` | 归档配置路径，默认 `config/archive.yml` |
| `DATABASE_URL` | 数据库连接，开发默认 `sqlite+aiosqlite:///./mcp.db`，生产建议 PostgreSQL asyncpg |
| `LOG_LEVEL` | 日志级别，如 `INFO`、`DEBUG` |
| `DINGTALK_CORP_ID` | 钉钉企业 ID |
| `DINGTALK_APP_KEY` | 钉钉应用 Key |
| `DINGTALK_APP_SECRET` | 钉钉应用 Secret，禁止提交 Git |
| `FEISHU_APP_ID` | 飞书 App ID |
| `FEISHU_APP_SECRET` | 飞书 App Secret，禁止提交 Git |
| `FEISHU_VERIFICATION_TOKEN` | 飞书事件订阅校验 Token |
| `AI_GATEWAY_CONFIG_PATH` | 通用 AI 客户端适配配置文件路径，默认 `config/ai-clients.example.yaml` |
| `AI_CLIENT_AUTH_TOKEN` | 本地 CLI/自动化 Agent 示例 Token，生产请接入正式密钥管理 |

`config/config.yaml.example` 展示了全部配置项，包括 SSE 连接上限、优雅停机超时、数据清理 cron、管理员白名单等。

完整 MCP 接口文档见 [docs/mcp-api.md](docs/mcp-api.md)。运行时 Swagger/OpenAPI 文档由 MCP Tool 注册表和代码元数据生成，避免维护第二套业务接口副本。

AI 客户端接入示例见 [docs/ai-client-connection-examples.md](docs/ai-client-connection-examples.md)，新增同类 AI 工具的配置化接入流程见 [docs/ai-client-onboarding.md](docs/ai-client-onboarding.md)。

## MCP Tool

HTTP 入口：

- `POST /mcp/tools/list`：列出工具。
- `POST /mcp/tools/call`：调用工具，响应头包含 `X-MCP-Version: 1.0.0`。
- `GET /mcp/events`：SSE 事件流。

已注册工具：

| Tool | 用途 |
|---|---|
| `document.create` | 创建文档 |
| `document.edit` | 编辑文档段落/追加内容 |
| `document.insert_table` | 插入表格 |
| `document.set_permission` | 设置文档权限 |
| `document.move` | 移动文档 |
| `document.export` | 导出文档 |
| `document.export_task_status` | 查询批量文档导出任务状态 |
| `report.generate` | 创建报告生成任务 |
| `report.get_task` | 查询报告任务状态 |
| `robot.send` | 发送机器人消息 |
| `robot.broadcast` | 向多个群广播消息 |
| `robot.query_history` | 查询机器人会话历史 |

示例请求：

```json
{
  "name": "document.create",
  "arguments": {
    "platform": "dingtalk",
    "corp_id": "demo-corp",
    "title": "MCP 示例文档",
    "dir_path": "/",
    "initial_content": "Hello MCP"
  }
}
```

## 示例脚本

```powershell
python examples/doc_operations.py --base-url http://127.0.0.1:3000 --platform dingtalk
python examples/report_generation.py --base-url http://127.0.0.1:3000 --platform dingtalk
python examples/robot_commands.py --base-url http://127.0.0.1:3000 --group-id demo-group
```

## Webhook

- `POST /webhook/dingtalk/{corp_id}`：钉钉机器人/事件入口。
- `POST /webhook/feishu/{app_id}`：飞书事件入口，支持 URL verification challenge 回显。

## 数据与审计

写操作通过服务层统一追加 `AuditLog`。报告任务持久化为 `ReportTask`，服务启动会将遗留 `processing` 任务重置为失败，避免重启后悬挂。

## 测试

```powershell
pytest
ruff check .
```

当前测试覆盖配置加载、模板渲染、命令解析、Mock 文档生命周期、Swagger OpenAPI 生成、Swagger UI 路由、Try it out 代理、CLI 契约、CLI 与 MCP 对齐、CLI 配置写入和业务 HTTP 调用。真实钉钉/飞书 API 需要在沙箱企业中补充凭证后做联调。
