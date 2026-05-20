# CLI、MCP、Swagger 数据结构对齐契约

## 总体规则

- MCP Tool 注册表 `src.router.mcp_router.TOOLS` 是业务能力清单唯一来源。
- Swagger OpenAPI 从运行时 `TOOLS` 生成；CLI 业务命令也必须映射同一 Tool 名称。
- CLI 不定义新的业务返回字段；`--output json` 的 `data` 必须等价于 MCP `/mcp/tools/call` 返回体中的 `result`。
- CLI 失败时的 `error.code` 和 `error.message` 必须与 MCP 错误语义一致；CLI 只允许增加 `next_steps` 和面向终端的中文提示。
- CLI 必须透传或生成 `trace_id`，便于与服务日志、审计日志和 Swagger Try it out 调试结果关联。

## 业务命令映射

| CLI 命令 | MCP Tool | Swagger 路径来源 | 说明 |
|---|---|---|---|
| `document create` | `document.create` | `/mcp/tools/document.create` | 创建云文档 |
| `document edit` | `document.edit` | `/mcp/tools/document.edit` | 写入或修改文档内容 |
| `document table` | `document.insert_table` | `/mcp/tools/document.insert_table` | 插入表格 |
| `document permission` | `document.set_permission` | `/mcp/tools/document.set_permission` | 设置文档权限 |
| `document move` | `document.move` | `/mcp/tools/document.move` | 移动归档文档 |
| `document export` | `document.export` | `/mcp/tools/document.export` | 导出文档 |
| `document export-status` | `document.export_task_status` | `/mcp/tools/document.export_task_status` | 查询导出任务 |
| `report generate` | `report.generate` | `/mcp/tools/report.generate` | 创建报告生成任务 |
| `report status` | `report.get_task` | `/mcp/tools/report.get_task` | 查询报告任务 |
| `robot send` | `robot.send` | `/mcp/tools/robot.send` | 发送机器人消息 |
| `robot broadcast` | `robot.broadcast` | `/mcp/tools/robot.broadcast` | 群发机器人消息 |
| `robot history` | `robot.query_history` | `/mcp/tools/robot.query_history` | 查询会话历史 |

## 运维命令映射

| CLI 命令 | 服务接口或配置来源 | 说明 |
|---|---|---|
| `service health` | `GET /health` | 查看存活状态 |
| `service ready` | `GET /ready` | 查看就绪状态 |
| `service status` | `/health` + `/ready` + 本地进程状态 | 综合状态 |
| `service cleanup` | `POST /internal/cleanup` | 受保护清理操作 |
| `config validate` | `src.core.config.AppConfig` | 配置结构校验 |
| `config credential-status` | 配置模型 + token 刷新探测 | 凭证状态诊断 |
| `docs status` | Swagger docs `/openapi.json` + 配置 | 文档服务状态 |
| `docs enable/disable/port/path` | `global_settings.swagger_docs_*` | 修改文档服务配置 |
| `diagnostics logs` | 日志文件、审计摘要或受保护内部查询接口 | 查看调用日志和最近失败请求 |
| `diagnostics connectivity` | `/health`、`/ready`、docs `/openapi.json`、平台连通性探测 | 连通性检测 |
| `diagnostics permission` | 既有权限检查逻辑和平台权限探测 | 权限自检 |
| `diagnostics recent-failures` | 日志与审计记录摘要 | 最近失败请求诊断 |

## Swagger 配置生效语义

CLI 修改 Swagger 或全局配置后，必须在结果中明确标识以下三类状态之一：

| 状态 | 含义 | 典型处理 |
|---|---|---|
| `runtime_applied` | 当前运行时已即时生效 | 直接提示验证命令 |
| `refresh_required` | 配置已写入，刷新状态或重新查询后可观察 | 提示执行 `docs status` 或访问 `/openapi.json` |
| `restart_required` | 配置已写入，但需要重启主服务或文档服务 | 提示执行 `service restart` 或人工重启 |

CLI 不得只输出“修改成功”而不说明生效状态。

## 输出模式边界

| 输出模式 | 成功输出 | 失败输出 |
|---|---|---|
| `human` | 中文摘要、关键字段、警告和下一步建议 | 中文错误原因、退出码、trace 标识和下一步建议 |
| `json` | 一个符合 `cli-result-contract.json` 的 JSON 对象 | 一个符合 `cli-result-contract.json` 的 JSON 对象，且 `ok=false` |
| `quiet` | 不输出正文，仅返回退出码 | 返回非零退出码；如调用方要求结构化输出，保留 JSON 诊断 |

## 输出对齐示例

MCP 成功响应：

```json
{
  "name": "document.create",
  "result": {
    "doc_id": "doc-123",
    "url": "https://example/doc-123"
  }
}
```

CLI JSON 成功响应：

```json
{
  "ok": true,
  "command": "document create",
  "operation_type": "business",
  "trace_id": "trace-123",
  "data": {
    "doc_id": "doc-123",
    "url": "https://example/doc-123"
  },
  "warnings": [],
  "next_steps": [],
  "exit_code": 0
}
```

MCP 失败响应：

```json
{
  "error": "permission_denied",
  "message": "无权执行该操作",
  "trace_id": "trace-123"
}
```

CLI JSON 失败响应：

```json
{
  "ok": false,
  "command": "document create",
  "operation_type": "business",
  "trace_id": "trace-123",
  "error": {
    "code": "permission_denied",
    "message": "无权执行该操作",
    "category": "permission",
    "retryable": false,
    "details": {}
  },
  "warnings": [],
  "next_steps": ["检查当前调用方是否具备目标企业和文档目录权限"],
  "exit_code": 4
}
```

## 退出码建议

| 退出码 | 场景 |
|---|---|
| `0` | 成功 |
| `2` | 参数错误或配置校验失败 |
| `3` | 服务不可用或连接失败 |
| `4` | 鉴权或权限失败 |
| `5` | 下游平台失败 |
| `6` | 命令执行被用户取消 |
| `10` | 未预期内部错误 |
