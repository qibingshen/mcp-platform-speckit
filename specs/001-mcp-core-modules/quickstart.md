# 快速启动指南：多平台MCP中控服务

**版本**: v1.0.0 | **最后更新**: 2026-05-19  
**适用**: 开发者本地调试、容器化部署、服务常驻三种运行模式

---

## 前置条件

| 工具 | 最低版本 | 检验命令 |
|---|---|---|
| Python | 3.11+ | `python --version` |
| Poetry | 1.7+ | `poetry --version` |
| Docker & Compose | v2+ | `docker compose version` |
| Git | 任意 | — |

钉钉/飞书平台：已创建应用并获取 `App Key` / `App Secret`（企业自建）或 `Suite Key` / `Suite Secret`（ISV）。

---

## 模式一：本地调试（推荐开发者）

### 1. 克隆并安装依赖

```bash
git clone <repo-url>
cd mcp-platform
poetry install
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，填入真实密钥（**禁止提交至 Git**）：

```env
# === 钉钉配置 ===
DINGTALK_APP_TYPE=internal          # internal 或 isv
DINGTALK_CORP_ID=ding1234xxxxx
DINGTALK_APP_KEY=dingxxxxxxxx
DINGTALK_APP_SECRET=your_app_secret_here
DINGTALK_AGENT_ID=1234567890
DINGTALK_DEFAULT_SPACE_ID=sp_xxxx
DINGTALK_ARCHIVE_DIR=/data/docs/dingtalk

# ISV 模式额外配置（internal 模式不填）
# DINGTALK_SUITE_KEY=xxxxx
# DINGTALK_SUITE_SECRET=xxxxx

# === 飞书配置 ===
FEISHU_APP_TYPE=internal
FEISHU_APP_ID=cli_xxxxxxx
FEISHU_APP_SECRET=your_feishu_secret_here
FEISHU_VERIFICATION_TOKEN=your_verification_token
FEISHU_DEFAULT_SPACE_ID=fs_space_xxx
FEISHU_ARCHIVE_DIR=/data/docs/feishu
FEISHU_BOT_APP_ID=cli_xxxxxxx

# === 数据库 ===
DATABASE_URL=sqlite:///./data/mcp_platform.db   # 本地 SQLite

# === 日志 ===
LOG_LEVEL=DEBUG
```

### 3. 初始化数据库

```bash
poetry run alembic upgrade head
```

### 4. 编辑企业配置（可选，多企业时使用）

```bash
cp config/config.yaml.example config/config.yaml
```

`config/config.yaml` 示例（单企业）：

```yaml
dingtalk:
  - corp_id: "${DINGTALK_CORP_ID}"
    app_type: "${DINGTALK_APP_TYPE}"
    app_key: "${DINGTALK_APP_KEY}"
    app_secret: "${DINGTALK_APP_SECRET}"
    agent_id: "${DINGTALK_AGENT_ID}"
    default_space_id: "${DINGTALK_DEFAULT_SPACE_ID}"
    archive_dir_path: "${DINGTALK_ARCHIVE_DIR}"

feishu:
  - feishu_app_type: "${FEISHU_APP_TYPE}"
    feishu_app_id: "${FEISHU_APP_ID}"
    feishu_app_secret: "${FEISHU_APP_SECRET}"
    feishu_verification_token: "${FEISHU_VERIFICATION_TOKEN}"
    feishu_default_space_id: "${FEISHU_DEFAULT_SPACE_ID}"
    feishu_archive_dir_path: "${FEISHU_ARCHIVE_DIR}"
    feishu_bot_app_id: "${FEISHU_BOT_APP_ID}"

global_settings:
  log_level: "${LOG_LEVEL}"
  audit_log_retention_days: 365
  conversation_retention_days: 90
  max_conversation_turns: 20
  report_async_timeout_sec: 60
  export_size_limit_mb: 50
  api_retry_max: 3
  api_retry_base_delay_ms: 500
```

### 5. 启动服务（热重载）

```bash
poetry run uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

### 6. 验证服务正常

```bash
# 全局健康检查
curl http://localhost:8000/health

# 钉钉平台健康（Token 连通性）
curl http://localhost:8000/health/dingtalk

# 飞书平台健康
curl http://localhost:8000/health/feishu

# 就绪检查（数据库 + 至少一个平台）
curl http://localhost:8000/ready
```

预期响应（all-ok）：
```json
{
  "status": "ok",
  "version": "1.0.0",
  "platform": { "dingtalk": "ok", "feishu": "ok" },
  "database": "ok"
}
```

### 7. 发起 MCP Tool 调用测试

```bash
# 测试文档创建（钉钉）
curl -X POST http://localhost:8000/mcp/call \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your_mcp_api_key>" \
  -d '{
    "method": "tools/call",
    "params": {
      "name": "doc_create",
      "arguments": {
        "platform": "dingtalk",
        "title": "测试文档",
        "dir_path": "/test/"
      }
    }
  }'

# 测试文档创建（飞书）
curl -X POST http://localhost:8000/mcp/call \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your_mcp_api_key>" \
  -d '{
    "method": "tools/call",
    "params": {
      "name": "doc_create",
      "arguments": {
        "platform": "feishu",
        "title": "测试文档-飞书",
        "dir_path": "/test/"
      }
    }
  }'
```

### 8. 订阅 SSE 事件流

```bash
# 用 curl 订阅异步任务推送
curl -N http://localhost:8000/mcp/events \
  -H "Authorization: Bearer <your_mcp_api_key>"
```

---

## 模式二：容器化部署（Docker Compose）

### 1. 创建密钥配置文件

```bash
cp .env.example .env
# 按模式一步骤编辑 .env
```

### 2. 启动全栈服务（含 PostgreSQL）

```bash
docker compose up -d
```

`docker-compose.yml` 包含：
- `mcp-server`：主服务（端口 8000）
- `postgres`：PostgreSQL 15（内部端口 5432）
- `adminer`：可选，数据库管理 UI（端口 8080）

### 3. 查看日志

```bash
docker compose logs -f mcp-server
```

### 4. 停止服务

```bash
docker compose down
```

> **生产提示**: 生产环境中 `postgres` 服务应使用外部托管数据库，在 `.env` 中设置 `DATABASE_URL=postgresql://...`，并移除 `docker-compose.yml` 中的 `postgres` 服务节。

---

## 模式三：服务常驻（systemd）

### 1. 安装到系统

```bash
# 创建专用系统用户
sudo useradd -r -s /sbin/nologin mcpplatform

# 部署代码
sudo mkdir -p /opt/mcp-platform
sudo cp -r . /opt/mcp-platform/
cd /opt/mcp-platform
sudo poetry install --no-dev

# 设置目录权限
sudo chown -R mcpplatform:mcpplatform /opt/mcp-platform /data/docs
```

### 2. 创建 systemd 服务文件

```bash
sudo tee /etc/systemd/system/mcp-platform.service << 'EOF'
[Unit]
Description=Multi-Platform MCP Service (DingTalk + Feishu)
After=network.target postgresql.service
Wants=postgresql.service

[Service]
Type=exec
User=mcpplatform
WorkingDirectory=/opt/mcp-platform
EnvironmentFile=/etc/mcp-platform/env
ExecStart=/opt/mcp-platform/.venv/bin/gunicorn \
    -k uvicorn.workers.UvicornWorker \
    -w 2 \
    -b 0.0.0.0:8000 \
    --timeout 120 \
    --graceful-timeout 30 \
    --access-logfile - \
    src.main:app
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF
```

### 3. 配置环境变量

```bash
sudo mkdir -p /etc/mcp-platform
sudo cp .env.example /etc/mcp-platform/env
sudo chmod 600 /etc/mcp-platform/env
# 编辑 /etc/mcp-platform/env 填入真实密钥
sudo nano /etc/mcp-platform/env
```

### 4. 启动和状态检查

```bash
sudo systemctl daemon-reload
sudo systemctl enable mcp-platform
sudo systemctl start mcp-platform
sudo systemctl status mcp-platform
```

---

## 运行测试

```bash
# 全量单元测试
poetry run pytest tests/unit/ -v

# 集成测试（需运行中的服务实例）
poetry run pytest tests/integration/ -v --base-url=http://localhost:8000

# 合规性测试（MCP Tool Schema 验证）
poetry run pytest tests/contract/ -v

# 生成覆盖率报告
poetry run pytest --cov=src --cov-report=html
open htmlcov/index.html
```

---

## 常见问题

### Q: 只配置了钉钉，飞书平台如何处理？

系统自动退化为单平台模式，飞书适配器不加载。调用 `platform=feishu` 的 Tool 时返回：
```json
{ "error": "platform_unavailable", "message": "飞书平台未配置，当前仅支持 dingtalk" }
```

### Q: Token 刷新失败怎么处理？

服务记录 `ERROR` 级别审计日志，`/health/dingtalk` 或 `/health/feishu` 返回 `degraded` 状态。服务继续运行，下次 APScheduler 刷新周期（100 分钟）会自动重试。手动触发刷新：
```bash
curl -X POST http://localhost:8000/admin/token/refresh \
  -H "Authorization: Bearer <admin_api_key>" \
  -d '{"platform": "dingtalk"}'
```

### Q: SSE 连接断开后如何重连？

客户端重新 `GET /mcp/events`，服务端会为新连接分配新的事件队列。进行中的异步任务完成事件会通过 SSE 推送至所有当前活跃连接。

### Q: 如何热加载话术配置？

修改 `config/speech/internal.yaml` 或 `config/speech/external.yaml` 后，`watchdog` 自动检测变更并在 3 秒内重新加载，无需重启服务。验证方法：
```bash
# 查看重载日志
journalctl -u mcp-platform -f | grep "speech"
```

### Q: 如何在本地使用 Mock 适配器（无真实钉钉/飞书应用）？

在 `.env` 中设置：
```env
MOCK_PLATFORM=dingtalk,feishu   # 逗号分隔，指定使用 mock 适配器的平台
```
Mock 适配器不调用真实平台 API，返回预定义的测试响应，适用于 CI 环境和开发调试。

---

## MCP 接口文档验收

本节用于验证新增的类 Swagger MCP 接口文档是否与当前运行时保持一致。

### 1. 查看正式接口文档

```powershell
code mcp-platform/docs/mcp-api.md
```

### 2. 校验机器可读合同 JSON

```powershell
python -m json.tool specs/001-mcp-core-modules/contracts/mcp-tools.swagger.json > $null
```

### 3. 启动服务并列出工具

```powershell
cd mcp-platform
..\.venv\Scripts\python.exe -m uvicorn src.main:app --host 0.0.0.0 --port 3000
```

另开终端：

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:3000/mcp/tools/list
```

预期工具数量为 12，且应覆盖以下模块：

- 文档操作类：`document.create`、`document.edit`、`document.insert_table`、`document.set_permission`、`document.move`、`document.export`、`document.export_task_status`
- 报告生成类：`report.generate`、`report.get_task`
- 机器人对话类：`robot.send`、`robot.broadcast`、`robot.query_history`

### 4. 对照文档执行一次 Tool 调用

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:3000/mcp/tools/call `
  -ContentType "application/json" `
  -Body '{"name":"document.create","arguments":{"platform":"dingtalk","corp_id":"demo-corp","title":"接口文档验收"}}'
```

### 5. 失败响应验收

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:3000/mcp/tools/call `
  -ContentType "application/json" `
  -Body '{"name":"document.create","arguments":{"corp_id":"demo-corp","title":"缺少 platform"}}'
```

预期返回 HTTP 400，错误码为 `missing_required_field`，响应体结构与 `mcp-platform/docs/mcp-api.md` 的失败示例一致。
