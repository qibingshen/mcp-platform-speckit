# Contract: 通用 MCP 适配网关

**Feature**: 005-ai-tool-mcp-adapter  
**Purpose**: 定义外部 AI 客户端连接、能力发现、工具调用、事件订阅和统一错误的业务契约。

## 1. 握手初始化

### Endpoint

`POST /mcp/initialize`

### Request

```json
{
  "protocolVersion": "1.0.0",
  "clientInfo": {
    "name": "generic-ai-client",
    "version": "1.0.0",
    "type": "ide_assistant",
    "vendor": "example"
  },
  "capabilities": {
    "tools": true,
    "resources": false,
    "sampling": false
  },
  "auth": {
    "type": "bearer",
    "tokenRef": "header:Authorization"
  }
}
```

### Response

```json
{
  "protocolVersion": "1.0.0",
  "serverInfo": {
    "name": "mcp-platform",
    "version": "0.1.0"
  },
  "session": {
    "sessionId": "ai-session-001",
    "clientId": "generic-ai-client",
    "clientType": "ide_assistant",
    "connectionMode": "http",
    "expiresInSeconds": 3600
  },
  "capabilities": {
    "tools": true,
    "events": true,
    "rateLimitHints": true
  }
}
```

### Rules

- 服务端必须被动接收客户端连接，不主动拉取客户端任务。
- 握手失败必须返回统一错误结构。
- 未知客户端按 `unknown` 类型处理，并应用最小权限策略。

## 2. 能力发现

### Endpoint

`POST /mcp/tools/list`

### Headers

| Header | Required | Description |
|---|---:|---|
| X-MCP-Version | no | 客户端声明协议版本 |
| X-AI-Client-ID | no | 客户端标识 |
| X-AI-Client-Type | no | 客户端类型 |
| Authorization | depends | 由适配规则决定 |

### Response

```json
{
  "tools": [
    {
      "name": "document.create",
      "description": "在指定平台创建新文档",
      "inputSchema": {
        "type": "object",
        "required": ["platform", "corp_id", "title"],
        "properties": {}
      },
      "metadata": {
        "capabilityGroup": "document",
        "riskLevel": "high",
        "sideEffects": ["online_document_write"],
        "permissionRequired": "document.write"
      }
    }
  ]
}
```

### Rules

- 返回能力必须经过客户端权限过滤。
- 每个工具必须包含 `name`、`description`、`inputSchema`。
- 对旧版本客户端，可隐藏新字段但不能破坏基础工具清单。

## 3. 工具调用

### Endpoint

`POST /mcp/tools/call`

### Request

```json
{
  "name": "test.deliver_report",
  "arguments": {
    "report_id": "report-001",
    "delivery_type": "online_document",
    "platform": "dingtalk",
    "target": "研发测试报告"
  },
  "context": {
    "sessionId": "ai-session-001",
    "requestId": "client-request-001"
  }
}
```

### Response

```json
{
  "name": "test.deliver_report",
  "result": {
    "ok": true,
    "document_url": "https://example.invalid/doc"
  },
  "traceId": "trace-001",
  "client": {
    "clientId": "generic-ai-client",
    "clientType": "ide_assistant"
  }
}
```

### Rules

- 网关必须先执行客户端识别、协议解析、参数转换、权限校验和限流，再进入原业务分发链路。
- 原业务分发链路返回后，网关按客户端适配规则封装响应。
- 同一业务能力在不同客户端协议下的业务结果必须一致。

## 4. 事件流

### Endpoint

`GET /mcp/events`

### Events

| Event | Description |
|---|---|
| ready | 连接就绪，包含协议版本和会话信息 |
| ping | 保活事件 |
| report.progress | 报告生成进度 |
| test.progress | 测试任务进度 |
| server_shutdown | 服务优雅关闭通知 |
| error | 统一事件错误 |

### Rules

- 事件连接应受全局、客户端类型和单独客户端连接数限制。
- 断开连接必须释放会话和连接计数。

## 5. 统一错误结构

```json
{
  "error": {
    "code": "permission_denied",
    "message": "客户端无权调用该能力",
    "details": {
      "capability": "robot.send",
      "clientType": "web_agent"
    }
  },
  "traceId": "trace-001"
}
```

### Error Codes

| Code | HTTP Status | Description |
|---|---:|---|
| client_not_allowed | 403 | 客户端被黑名单或策略拒绝 |
| permission_denied | 403 | 客户端无权调用能力 |
| rate_limited | 429 | 调用频率超过限制 |
| protocol_version_unsupported | 400 | 协议版本不兼容 |
| adapter_rule_not_found | 400 | 未找到匹配适配规则 |
| invalid_arguments | 422 | 参数转换或 schema 校验失败 |
| tool_not_found | 404 | 工具不存在或未开放 |
| internal_error | 500 | 服务端内部错误，响应必须脱敏 |
