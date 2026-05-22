# Contract: AI 客户端审计统计与运维查询

**Feature**: 005-ai-tool-mcp-adapter

## 1. 查询客户端调用日志

### Endpoint

`GET /internal/ai-clients/invocations`

### Query Parameters

| Name | Required | Description |
|---|---:|---|
| client_type | no | 客户端类型 |
| client_id | no | 单独工具标识 |
| capability_group | no | 能力分组 |
| capability_name | no | 能力名称 |
| status | no | 调用状态 |
| started_after | no | 起始时间 |
| started_before | no | 结束时间 |
| limit | no | 返回数量，默认 50，最大 200 |

### Response

```json
{
  "items": [
    {
      "invocationId": "inv-001",
      "traceId": "trace-001",
      "clientId": "generic_mcp_ide",
      "clientType": "ide_assistant",
      "toolFamily": "generic_mcp",
      "connectionMode": "http",
      "protocolVersion": "1.0.0",
      "capabilityName": "document.create",
      "capabilityGroup": "document",
      "requestStatus": "succeeded",
      "startedAt": "2026-05-22T10:00:00Z",
      "finishedAt": "2026-05-22T10:00:01Z",
      "durationMs": 1000,
      "errorCode": null
    }
  ],
  "nextCursor": null
}
```

## 2. 查询客户端分类统计

### Endpoint

`GET /internal/ai-clients/statistics`

### Query Parameters

| Name | Required | Description |
|---|---:|---|
| bucket | yes | `hour` 或 `day` |
| client_type | no | 客户端类型 |
| client_id | no | 单独工具标识 |
| capability_group | no | 能力分组 |
| started_after | yes | 起始时间 |
| started_before | yes | 结束时间 |

### Response

```json
{
  "bucket": "hour",
  "items": [
    {
      "timeBucket": "2026-05-22T10:00:00Z",
      "clientType": "ide_assistant",
      "clientId": "generic_mcp_ide",
      "capabilityGroup": "document",
      "totalCount": 120,
      "successCount": 118,
      "failureCount": 1,
      "rateLimitedCount": 1,
      "p95DurationMs": 800
    }
  ]
}
```

## 3. 策略生效检查

### Endpoint

`POST /internal/ai-clients/policies/evaluate`

### Request

```json
{
  "clientId": "generic_mcp_ide",
  "clientType": "ide_assistant",
  "capabilityName": "robot.send",
  "connectionMode": "http"
}
```

### Response

```json
{
  "allowed": false,
  "reason": "side_effect_permission_required",
  "policyId": "ide_standard",
  "matchedRule": "robot_send_requires_explicit_permission"
}
```

## Rules

- 运维查询接口必须只面向内部管理入口，不对外部 AI 客户端开放。
- 所有响应不得包含密钥、原始 token、完整请求正文或未脱敏响应正文。
- 统计数据必须可追溯到原始调用记录。
