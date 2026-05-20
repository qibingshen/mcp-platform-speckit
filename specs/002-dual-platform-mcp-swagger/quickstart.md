# Quickstart: 双平台办公 MCP 服务与 Swagger 在线文档

## 1. 本地准备

```powershell
cd mcp-platform
..\.venv\Scripts\python.exe -m pip install -e .[dev]
Copy-Item config\config.yaml.example config\config.yaml
```

在 `config/config.yaml` 或环境变量中配置至少一个 DingTalk 或 Feishu 企业应用。密钥字段保持 `${ENV_NAME}` 形式，通过 `.env` 或系统环境变量注入。

## 2. Swagger 文档配置

在 `global_settings` 增加或确认以下配置：

```yaml
global_settings:
  swagger_docs_enabled: true
  swagger_docs_host: 0.0.0.0
  swagger_docs_port: 8080
  swagger_docs_paths:
    - /swagger
    - /docs
  swagger_docs_openapi_path: /openapi.json
  swagger_docs_try_it_out_enabled: true
  swagger_docs_environment_policy: manual
```

生产环境关闭：

```yaml
global_settings:
  swagger_docs_enabled: false
```

## 3. 启动服务

```powershell
cd mcp-platform
..\.venv\Scripts\python.exe -m uvicorn src.main:app --host 0.0.0.0 --port 3000
```

预期结果：

- MCP 主服务监听 `http://localhost:3000`
- Swagger 文档服务在启用时监听 `http://localhost:8080`
- 浏览器可访问 `http://localhost:8080/swagger` 或 `http://localhost:8080/docs`
- OpenAPI JSON 可访问 `http://localhost:8080/openapi.json`

## 4. 验证核心 MCP 服务不变

```powershell
Invoke-RestMethod http://localhost:3000/health
Invoke-RestMethod -Method Post http://localhost:3000/mcp/tools/list -Headers @{"X-MCP-Version"="1.0.0"}
```

验收点：

- `/mcp/tools/list` 返回的工具数量与 Swagger 页面展示的业务接口数量一致。
- 所有 Tool 的 `required` 字段和参数 schema 与 OpenAPI 展示一致。

## 5. 验证 Swagger Try it out

在 Swagger UI 中选择一个只读或 Mock 环境安全的工具，例如 `report.get_task` 或 `robot.query_history`，填写合法鉴权和参数后执行。

验收点：

- 返回结构与直接调用 `/mcp/tools/call` 一致。
- 401/403/400 等错误仍使用标准 MCP 错误格式。
- 写操作不会绕过鉴权、权限、平台路由、审计日志或 trace_id。

## 6. 验证端口冲突降级

先占用文档端口，再启动 MCP 主服务：

```powershell
# 在另一个终端占用 8080 后启动主服务
cd mcp-platform
..\.venv\Scripts\python.exe -m uvicorn src.main:app --host 0.0.0.0 --port 3000
```

验收点：

- 核心 MCP 主服务仍可访问 `/health`。
- 日志中出现 `swagger_docs_start_failed` 或等价结构化诊断。
- 修改 `swagger_docs_port` 后重启可恢复文档访问。

## 7. 验证生产关闭

将 `swagger_docs_enabled=false` 后启动：

```powershell
Invoke-WebRequest http://localhost:8080/swagger
```

验收点：

- 文档端口不可访问或未监听。
- `http://localhost:3000/health` 仍正常。
- `/mcp/tools/list` 和 `/mcp/tools/call` 行为不变。

## 8. 测试命令

```powershell
cd mcp-platform
..\.venv\Scripts\python.exe -m pytest tests\contract\test_swagger_docs_contract.py
..\.venv\Scripts\python.exe -m pytest tests\unit\test_openapi_builder.py tests\unit\test_swagger_docs_config.py
..\.venv\Scripts\python.exe -m pytest tests\integration\test_swagger_docs_service.py
..\.venv\Scripts\python.exe -m pytest tests
..\.venv\Scripts\python.exe -m ruff check src tests
```

## 9. 部署要点

- 容器需要暴露 MCP 主服务端口和可选 Swagger 文档端口。
- 生产环境建议默认关闭 Swagger 文档服务，仅在受控网络或联调窗口开启。
- 文档服务不持久化业务数据，不新增数据库迁移。
- Swagger Try it out 面向真实环境时可能触发真实写操作，必须使用受控凭证和权限范围。
