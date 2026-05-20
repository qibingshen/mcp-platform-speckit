# 多平台 MCP 中控服务（钉钉 + 飞书）

面向企业内部自动化场景的双平台 MCP 服务。服务以统一抽象屏蔽钉钉、飞书差异，上层 MCP 调用无需感知具体平台 SDK，当前核心能力覆盖文档基础操作、标准化报告生成、机器人基础收发。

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

`config/config.yaml.example` 展示了全部配置项，包括 SSE 连接上限、优雅停机超时、数据清理 cron、管理员白名单等。

完整 MCP 接口文档见 [docs/mcp-api.md](docs/mcp-api.md)。该文档按类 Swagger 格式维护请求参数、响应结构、错误码和示例。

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

当前测试覆盖配置加载、模板渲染、命令解析和 Mock 文档生命周期。真实钉钉/飞书 API 需要在沙箱企业中补充凭证后做联调。
