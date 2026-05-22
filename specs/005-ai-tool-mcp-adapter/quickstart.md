# Quickstart: 通用化 AI 工具 MCP 接入适配

**Feature**: 005-ai-tool-mcp-adapter  
**Audience**: 开发、测试、运维和后续接入同类 AI 工具的实施人员

## 1. 前置条件

- 已完成既有双平台文档、报告、机器人、Swagger、CLI、自动化测试和推送能力的回归验证。
- 已配置 `mcp-platform/.env`、`config/config.yaml` 和 `config/archive.yml`。
- 本地 Python 版本满足 `>=3.11`。
- 从仓库根目录进入 `mcp-platform` 执行命令。

## 2. 安装依赖

```powershell
cd mcp-platform
..\.venv\Scripts\python.exe -m pip install -e .[dev]
```

## 3. 准备 AI 客户端接入配置

1. 复制计划契约中的模板到运行配置目录，例如 `config/ai-clients.yaml`。
2. 将敏感信息放入 `.env`，不要写入 YAML 明文。
3. 至少配置以下内容：
   - `ai_gateway.enabled`
   - `client_profiles`
   - `adapter_rules`
   - `access_policies`
   - `version_policies`
   - `audit.redact_fields`

## 4. 启动服务

```powershell
cd mcp-platform
..\.venv\Scripts\python.exe -m uvicorn src.main:app --host 127.0.0.1 --port 3000
```

## 5. 验证标准 MCP 服务端握手

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:3000/mcp/initialize -ContentType 'application/json' -Body '{"protocolVersion":"1.0.0","clientInfo":{"name":"generic-ai-client","version":"1.0.0","type":"ide_assistant"},"capabilities":{"tools":true}}'
```

期望：返回 `serverInfo`、`session` 和能力声明；未知客户端应被识别并应用默认安全策略。

## 6. 验证能力发现

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:3000/mcp/tools/list -Headers @{'X-AI-Client-ID'='generic_mcp_ide'; 'X-AI-Client-Type'='ide_assistant'}
```

期望：返回经过权限过滤的工具清单，每个工具包含 `name`、`description`、`inputSchema` 和能力元数据。

## 7. 验证工具调用转发

```powershell
$body = @{
  name = 'test.get_task'
  arguments = @{ task_id = 'not-exists' }
  context = @{ requestId = 'quickstart-001' }
} | ConvertTo-Json -Depth 6
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:3000/mcp/tools/call -ContentType 'application/json' -Headers @{'X-AI-Client-ID'='generic_mcp_ide'; 'X-AI-Client-Type'='ide_assistant'} -Body $body
```

期望：请求经过网关识别、权限校验和审计记录后，转发到原有业务分发链路；响应按客户端规范封装。

## 8. 验证权限和限流

- 使用未知客户端调用 `robot.send`，期望返回权限错误。
- 使用允许客户端连续高频调用高风险能力，期望超过阈值后返回 `rate_limited`。
- 使用黑名单客户端请求 `tools/list`，期望连接或能力发现被拒绝。

## 9. 验证审计统计

```powershell
Invoke-RestMethod -Method Get -Uri 'http://127.0.0.1:3000/internal/ai-clients/invocations?limit=20'
Invoke-RestMethod -Method Get -Uri 'http://127.0.0.1:3000/internal/ai-clients/statistics?bucket=hour&started_after=2026-05-22T00:00:00Z&started_before=2026-05-23T00:00:00Z'
```

期望：能按客户端类型、单独工具、能力分组、结果状态和耗时查看调用记录与聚合统计。

## 10. 回归验证

```powershell
cd mcp-platform
..\.venv\Scripts\python.exe -m pytest tests/unit/test_ai_gateway_schemas.py tests/unit/test_ai_protocol_adapter.py tests/unit/test_ai_policy_engine.py tests/unit/test_ai_connection_manager.py tests/unit/test_ai_invocation_repository.py
..\.venv\Scripts\python.exe -m pytest tests/contract/test_ai_gateway_contract.py tests/integration/test_ai_gateway_flow.py tests/integration/test_ai_gateway_concurrency.py
..\.venv\Scripts\python.exe -m pytest tests
..\.venv\Scripts\python.exe -m ruff check src tests
```

必须确认：新增适配网关后，原有业务、测试、运维和推送规则不发生破坏性变化。

期望输出：AI 网关单元、契约、集成测试全部通过；全量 `tests` 通过；`ruff check` 无错误。
