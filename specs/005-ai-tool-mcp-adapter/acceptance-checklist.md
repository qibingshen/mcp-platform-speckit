# 通用 AI 工具 MCP 适配专项验收清单

## AIA-001 标准 MCP 服务端接入

- 验证命令：`..\.venv\Scripts\python.exe -m pytest tests/contract/test_ai_gateway_contract.py`
- 覆盖点：`POST /mcp/initialize`、`POST /mcp/tools/list`、`POST /mcp/tools/call`。

## AIA-002 全品类 AI 开发客户端兼容

- 验证命令：`..\.venv\Scripts\python.exe -m pytest tests/unit/test_ai_protocol_adapter.py tests/integration/test_ai_gateway_flow.py`
- 覆盖点：IDE、本地 CLI、桌面客户端、网页 Agent、自动化 Agent、未知客户端。

## AIA-003 协议差异适配

- 验证命令：`..\.venv\Scripts\python.exe -m pytest tests/unit/test_ai_protocol_adapter.py`
- 覆盖点：Header Token、签名 Header、嵌套参数、字段别名、旧版本降级。

## AIA-004 权限与副作用保护

- 验证命令：`..\.venv\Scripts\python.exe -m pytest tests/unit/test_ai_policy_engine.py`
- 覆盖点：allowlist、denylist、能力组、禁用能力、副作用能力保护。

## AIA-005 限流与背压

- 验证命令：`..\.venv\Scripts\python.exe -m pytest tests/unit/test_ai_policy_engine.py tests/unit/test_ai_connection_manager.py`
- 覆盖点：客户端、客户端类型、能力、SSE 和全局连接上限。

## AIA-006 调用审计与统计

- 验证命令：`..\.venv\Scripts\python.exe -m pytest tests/unit/test_ai_invocation_repository.py tests/contract/test_ai_gateway_contract.py`
- 覆盖点：成功、失败、拒绝、限流记录，内部查询与统计接口。

## AIA-007 混合并发稳定性

- 验证命令：`..\.venv\Scripts\python.exe -m pytest tests/integration/test_ai_gateway_concurrency.py`
- 覆盖点：多类客户端并发调用隔离、SSE 连接治理。

## AIA-008 原有能力完整保留

- 验证命令：`..\.venv\Scripts\python.exe -m pytest tests`
- 覆盖点：原文档、报告、机器人、测试中心、CLI、Swagger、Webhook、运维接口回归。

## 最终回归记录

- 单元测试：`tests/unit/test_ai_gateway_schemas.py tests/unit/test_ai_protocol_adapter.py tests/unit/test_ai_policy_engine.py tests/unit/test_ai_connection_manager.py tests/unit/test_ai_invocation_repository.py`，29 passed。
- 契约与集成测试：`tests/contract/test_ai_gateway_contract.py tests/integration/test_ai_gateway_flow.py tests/integration/test_ai_gateway_concurrency.py`，11 passed。
- AI 网关最终组合验证：上述单元、契约、集成测试合并执行，40 passed。
- 全量测试：`..\.venv\Scripts\python.exe -m pytest tests -q`，全部通过；保留既有 `PytestCollectionWarning`，原因是若干业务类以 `Test` 开头但不是 pytest 测试类。
- Ruff：`..\.venv\Scripts\python.exe -m ruff check src tests`，All checks passed。
