# MCP 接口文档

**版本**: 1.0.0  
**适用服务**: 多平台 MCP 中控服务（钉钉 + 飞书）  
**权威存放目录**: `mcp-platform/docs/mcp-api.md`  
**机器可读合同**: `specs/001-mcp-core-modules/contracts/mcp-tools.swagger.json`

本文档是当前项目对外 MCP Tool 的标准化接口定义。后续开发、测试、示例脚本和 README 必须以本文档为准；业务逻辑和架构不因本文档补充发生变化。Swagger 在线文档由运行时 MCP Tool 注册表、代码元数据和统一错误码表生成，仅用于接口查阅、联调对接和受控在线调试。

## Swagger 在线文档

Swagger 文档服务是独立附属能力，不替代 MCP 调用方式，不新增独立业务执行入口。核心业务仍通过 `POST /mcp/tools/call` 执行。

### 访问地址

默认联调配置：

```text
http://127.0.0.1:8080/swagger
http://127.0.0.1:8080/docs
http://127.0.0.1:8080/openapi.json
```

### 配置项

| 配置 | 默认值 | 说明 |
|---|---|---|
| `swagger_docs_enabled` | `false` | 是否启用 Swagger 文档服务 |
| `swagger_docs_host` | `127.0.0.1` | 文档服务监听地址 |
| `swagger_docs_port` | `8080` | 文档服务端口，可用于规避端口冲突 |
| `swagger_docs_paths` | `[/swagger, /docs]` | Swagger UI 页面路径 |
| `swagger_docs_openapi_path` | `/openapi.json` | OpenAPI JSON 路径 |
| `swagger_docs_try_it_out_enabled` | `true` | 是否启用网页在线调试入口 |
| `swagger_docs_environment_policy` | `manual` | 环境策略；`production` 会强制关闭文档服务 |
| `core_mcp_base_url` | `http://127.0.0.1:3000` | Try it out 代理到核心 MCP 主服务的地址 |

### Try it out 边界

Swagger 页面在线调试请求统一提交到 `/swagger/try-it-out`，服务端再代理到核心 MCP 主服务的 `/mcp/tools/call`。该链路必须复用正常 MCP 鉴权、权限校验、平台路由、审计日志、trace_id 和错误响应。对真实环境执行写操作时，会产生真实文档、报告或机器人消息副作用。

### 生产安全

生产环境默认关闭 Swagger 文档服务。即使文档端口冲突或文档服务关闭，核心 MCP 主服务仍应保持 `/health`、`/mcp/tools/list` 和 `/mcp/tools/call` 可用。

## 全局调用约定

### Base URL

```text
http://127.0.0.1:3000
```

### 协议端点

| 方法 | 路径 | 说明 |
|---|---|---|
| `POST` | `/mcp/tools/list` | 获取已注册 MCP Tool 列表 |
| `POST` | `/mcp/tools/call` | 调用指定 MCP Tool |
| `GET` | `/mcp/events` | 订阅 SSE 事件流 |

### 统一请求结构

所有 Tool 均通过 `POST /mcp/tools/call` 调用：

```json
{
    "name": "document.create",
    "arguments": {
        "platform": "dingtalk",
        "corp_id": "demo-corp"
    }
}
```

### 统一成功响应结构

```json
{
    "name": "document.create",
    "result": {}
}
```

### 统一失败响应结构

```json
{
    "error": "missing_required_field",
    "message": "缺少必填参数：platform",
    "field": "platform",
    "allowed": ["dingtalk", "feishu"],
    "trace_id": "trace-id"
}
```

### 响应头

| Header | 说明 |
|---|---|
| `X-MCP-Version: 1.0.0` | 当前服务支持的 MCP 接口版本 |
| `Content-Type: application/json` | Tool 调用响应 |
| `Content-Type: text/event-stream` | SSE 事件流响应 |

## 全局状态码与错误码

| HTTP 状态 | 错误码 | 含义 | 典型场景 |
|---|---|---|---|
| `400` | `missing_required_field` | 缺少必填字段 | `name`、`platform`、`corp_id`、`doc_id` 等缺失 |
| `400` | `invalid_platform` | 平台参数非法 | `platform` 不是 `dingtalk` 或 `feishu` |
| `400` | `platform_disabled` | 平台未启用 | 配置未启用目标平台 |
| `401` | `unauthorized` | 认证失败 | 平台 token 或管理 token 无效 |
| `403` | `permission_denied` | 权限不足 | 文档权限不足、平台 API 拒绝 |
| `404` | `resource_not_found` | 资源不存在 | 文档、空间、任务不存在 |
| `404` | `tool_not_found` | Tool 不存在 | `name` 不在已注册工具列表中 |
| `429` | `rate_limit_exceeded` | 平台 API 限流 | 退避重试耗尽后返回 |
| `502` | `platform_api_error` | 平台 API 调用失败 | 钉钉/飞书 SDK 返回未映射错误 |
| `503` | `sse_capacity_exceeded` | SSE 连接数超限 | 超过 `sse_max_connections` |
| `500` | `internal_error` | 服务内部错误 | 未捕获异常 |

## 通用字段与平台差异

| 字段 | 类型 | 通用/平台特有 | 说明 |
|---|---|---|---|
| `platform` | string | 通用 | 必填，枚举：`dingtalk`、`feishu` |
| `corp_id` | string | 通用语义，平台值不同 | 钉钉传 `corp_id`；飞书传 `feishu_app_id` 或企业配置中的应用标识 |
| `doc_id` | string | 通用语义，平台值不同 | 平台返回的不透明文档 ID，不允许调用方自行拼接 |
| `group_id` | string | 通用语义，平台值不同 | 钉钉群会话 ID 或飞书 chat ID |
| `member_id` | string | 通用语义，平台值不同 | 钉钉 userId/deptId 或飞书 user/open_id/department_id |
| `dir_path` / `target_dir_path` | string | 通用 | 业务归档路径，平台适配器负责映射到真实知识库/空间 |
| `feishu_default_space_id` | config | 飞书特有 | 不作为 Tool 入参，通过配置提供飞书默认知识库空间 |
| `robot_webhook_token` | config | 钉钉特有 | 钉钉事件签名校验密钥 |
| `feishu_verification_token` / `feishu_encrypt_key` | config | 飞书特有 | 飞书事件校验与解密配置 |

## 文档操作类

### document.create

在指定平台创建新文档。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `platform` | string enum | 是 | 无 | `dingtalk` 或 `feishu` |
| `corp_id` | string | 是 | 无 | 企业/应用标识 |
| `title` | string | 是 | 无 | 文档标题 |
| `dir_path` | string | 否 | 平台/配置默认目录 | 创建目录路径 |
| `initial_content` | string | 否 | 空 | 初始正文 |
| `template_id` | string | 否 | 空 | 模板 ID |
| `operator_id` | string | 否 | 空 | 操作者 ID，写入审计 |

响应结构：

```json
{
    "doc_id": "doc_xxx",
    "title": "MCP 示例文档",
    "url": "https://...",
    "dir_path": "/",
    "created_at": "2026-05-20T00:00:00Z"
}
```

请求示例：

```json
{
    "name": "document.create",
    "arguments": {
        "platform": "feishu",
        "corp_id": "cli_xxxxxxxx",
        "title": "MCP 示例文档",
        "dir_path": "/",
        "initial_content": "Hello MCP"
    }
}
```

### document.edit

编辑指定文档的块内容。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `platform` | string enum | 是 | 无 | `dingtalk` 或 `feishu` |
| `corp_id` | string | 是 | 无 | 企业/应用标识 |
| `doc_id` | string | 是 | 无 | 文档 ID |
| `edits` | array<object> | 是 | 无 | 编辑操作数组，由适配器解释 |
| `operator_id` | string | 否 | 空 | 操作者 ID |

响应结构同 `document.create` 的 `DocumentInfo`。

请求示例：

```json
{
    "name": "document.edit",
    "arguments": {
        "platform": "dingtalk",
        "corp_id": "demo-corp",
        "doc_id": "doc_xxx",
        "edits": [
            {"type": "append", "content": "新增段落"}
        ]
    }
}
```

### document.insert_table

在文档中插入表格。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `platform` | string enum | 是 | 无 | `dingtalk` 或 `feishu` |
| `corp_id` | string | 是 | 无 | 企业/应用标识 |
| `doc_id` | string | 是 | 无 | 文档 ID |
| `rows` | array<array<any>> | 是 | 无 | 表格行数据 |
| `columns` | array<string> | 否 | 空 | 表头列 |
| `insert_at` | string | 否 | 平台默认位置 | 插入位置标识 |

响应结构同 `DocumentInfo`。

请求示例：

```json
{
    "name": "document.insert_table",
    "arguments": {
        "platform": "dingtalk",
        "corp_id": "demo-corp",
        "doc_id": "doc_xxx",
        "columns": ["指标", "值"],
        "rows": [["完成率", "95%"]]
    }
}
```

### document.set_permission

设置文档成员权限。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `platform` | string enum | 是 | 无 | `dingtalk` 或 `feishu` |
| `corp_id` | string | 是 | 无 | 企业/应用标识 |
| `doc_id` | string | 是 | 无 | 文档 ID |
| `member_id` | string | 是 | 无 | 用户/部门/全员标识 |
| `member_type` | string enum | 否 | `user` | `user`、`department`、`all` |
| `role` | string enum | 否 | `reader` | `reader`、`editor`、`owner` |

响应结构：

```json
{"ok": true}
```

请求示例：

```json
{
    "name": "document.set_permission",
    "arguments": {
        "platform": "dingtalk",
        "corp_id": "demo-corp",
        "doc_id": "doc_xxx",
        "member_id": "user_xxx",
        "member_type": "user",
        "role": "reader"
    }
}
```

### document.move

移动文档到指定目录。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `platform` | string enum | 是 | 无 | `dingtalk` 或 `feishu` |
| `corp_id` | string | 是 | 无 | 企业/应用标识 |
| `doc_id` | string | 是 | 无 | 文档 ID |
| `target_dir_path` | string | 是 | 无 | 目标目录 |

响应结构同 `DocumentInfo`。

请求示例：

```json
{
    "name": "document.move",
    "arguments": {
        "platform": "feishu",
        "corp_id": "cli_xxxxxxxx",
        "doc_id": "doc_xxx",
        "target_dir_path": "/归档"
    }
}
```

### document.export

导出单个文档。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `platform` | string enum | 是 | 无 | `dingtalk` 或 `feishu` |
| `corp_id` | string | 是 | 无 | 企业/应用标识 |
| `doc_id` | string | 是 | 无 | 文档 ID |
| `format` | string enum | 否 | `pdf` | `pdf`、`word`、`markdown` |

响应结构：

```json
{
    "doc_id": "doc_xxx",
    "format": "pdf",
    "download_url": "https://...",
    "size_bytes": 1024,
    "expires_at": "2026-05-20T01:00:00Z"
}
```

请求示例：

```json
{
    "name": "document.export",
    "arguments": {
        "platform": "dingtalk",
        "corp_id": "demo-corp",
        "doc_id": "doc_xxx",
        "format": "pdf"
    }
}
```

### document.export_task_status

查询批量文档导出任务状态。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `platform` | string enum | 是 | 无 | `dingtalk` 或 `feishu`；用于保持所有 MCP Tool 契约一致 |
| `task_id` | string | 是 | 无 | 批量导出任务 ID |

响应结构：

```json
{
    "task_id": "task_xxx",
    "status": "completed",
    "progress": 100,
    "output_url": "https://...",
    "failure_reason": null
}
```

请求示例：

```json
{
    "name": "document.export_task_status",
    "arguments": {
        "platform": "dingtalk",
        "task_id": "task_xxx"
    }
}
```

## 报告生成类

### report.generate

异步生成报告。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `platform` | string enum | 是 | 无 | `dingtalk` 或 `feishu` |
| `corp_id` | string | 是 | 无 | 企业/应用标识 |
| `template_id` | string | 是 | 无 | 模板 ID，如 `tpl_daily`、`tpl_project`、`tpl_stats` |
| `report_title` | string | 是 | 无 | 报告标题 |
| `data_source_type` | string enum | 否 | `manual` | 当前实现：`manual`、`http_json` |
| `data_source_config` | object | 否 | `{}` | 数据源配置 |
| `target_dir_path` | string | 否 | `/mcp-archive` | 报告归档目录 |
| `operator_id` | string | 否 | `mcp:unknown` | 触发方标识 |

响应结构：

```json
{
    "task_id": "task_xxx",
    "status": "pending"
}
```

请求示例：

```json
{
    "name": "report.generate",
    "arguments": {
        "platform": "dingtalk",
        "corp_id": "demo-corp",
        "template_id": "tpl_daily",
        "report_title": "日报_20260520",
        "data_source_type": "manual",
        "data_source_config": {}
    }
}
```

### report.get_task

查询报告任务状态。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `platform` | string enum | 是 | 无 | `dingtalk` 或 `feishu`；用于保持所有 MCP Tool 契约一致 |
| `task_id` | string | 是 | 无 | 报告任务 ID |

响应结构：

```json
{
    "task_id": "task_xxx",
    "status": "completed",
    "doc_id": "doc_xxx",
    "doc_url": "https://...",
    "error_code": null,
    "error_message": null
}
```

请求示例：

```json
{
    "name": "report.get_task",
    "arguments": {
        "platform": "dingtalk",
        "task_id": "task_xxx"
    }
}
```

## 机器人对话类

### robot.send

通过平台机器人发送消息。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `platform` | string enum | 是 | 无 | `dingtalk` 或 `feishu` |
| `corp_id` | string | 是 | 无 | 企业/应用标识 |
| `group_id` | string | 是 | 无 | 群 ID |
| `content` | string | 是 | 无 | 消息正文 |
| `message_type` | string enum | 否 | `text` | `text`、`markdown`、`card` |
| `speech_channel` | string enum | 否 | `internal` | `internal`、`external` |

响应结构：

```json
{"message_id": "msg_xxx"}
```

请求示例：

```json
{
    "name": "robot.send",
    "arguments": {
        "platform": "feishu",
        "corp_id": "cli_xxxxxxxx",
        "group_id": "chat_xxx",
        "content": "hello",
        "message_type": "text",
        "speech_channel": "internal"
    }
}
```

### robot.broadcast

向多个群发送同一消息。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `platform` | string enum | 是 | 无 | `dingtalk` 或 `feishu` |
| `corp_id` | string | 是 | 无 | 企业/应用标识 |
| `group_ids` | array<string> | 是 | 无 | 群 ID 列表 |
| `content` | string | 是 | 无 | 消息正文 |
| `message_type` | string enum | 否 | `text` | `text`、`markdown`、`card` |
| `speech_channel` | string enum | 否 | `internal` | `internal`、`external` |

响应结构：

```json
{
    "messages": [
        {"group_id": "group-a", "message_id": "msg-a"}
    ]
}
```

请求示例：

```json
{
    "name": "robot.broadcast",
    "arguments": {
        "platform": "dingtalk",
        "corp_id": "demo-corp",
        "group_ids": ["group-a", "group-b"],
        "content": "系统通知",
        "message_type": "text",
        "speech_channel": "internal"
    }
}
```

### robot.query_history

查询机器人会话历史。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `platform` | string enum | 是 | 无 | `dingtalk` 或 `feishu` |
| `corp_id` | string | 是 | 无 | 企业/应用标识 |
| `group_id` | string | 否 | 空 | 群 ID 过滤 |
| `user_id` | string | 否 | 空 | 用户 ID 过滤 |
| `limit` | integer | 否 | `50` | 1 到 200 |

响应结构：

```json
{
    "items": [
        {
            "message_id": "msg_xxx",
            "session_id": "dingtalk:group:user",
            "group_id": "group",
            "sender_id": "user",
            "content": "hello",
            "direction": "inbound",
            "matched_command": "/帮助",
            "timestamp": "2026-05-20T00:00:00Z"
        }
    ]
}
```

请求示例：

```json
{
    "name": "robot.query_history",
    "arguments": {
        "platform": "dingtalk",
        "corp_id": "demo-corp",
        "group_id": "group",
        "limit": 50
    }
}
```

## 智能测试中心类

### test.run

创建并执行智能测试任务，支持 Swagger 接口自动化、接口性能测试和页面自动化测试。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `test_types` | array<string> | 是 | 无 | `swagger`、`performance`、`ui` 可组合 |
| `target_url` | string | 否 | 空 | 被测服务 URL 或页面 URL |
| `swagger_file` | string | 否 | 空 | 本地 Swagger/OpenAPI JSON/YAML 文件路径 |
| `environment` | string | 否 | `test` | 环境标识；生产性能测试默认阻断 |
| `concurrency` | integer | 否 | `1` | 并发数 |
| `duration_seconds` | integer | 否 | 空 | 性能测试持续时长 |
| `request_total` | integer | 否 | 空 | 性能测试请求总数 |
| `max_rate_per_second` | integer | 否 | 空 | 最大请求速率，用于限流保护 |
| `requirement` | string | 否 | 空 | 页面自动化需求描述 |
| `llm` | object | 否 | 空 | 大模型配置，未配置时降级分析 |
| `push` | object | 否 | `{}` | 报告推送配置 |
| `document` | object | 否 | `{}` | 云文档归档配置 |
| `report_mode` | string enum | 否 | `brief` | `brief`、`full`、`custom` |
| `risk_policy` | string enum | 否 | `skip_dangerous` | `skip_dangerous`、`confirm_required`、`allow_explicit` |

响应结构：

```json
{
    "task_id": "test_xxx",
    "status": "completed",
    "progress": 100,
    "summary": {
        "total": 12,
        "passed": 10,
        "failed": 1,
        "skipped": 1
    },
    "report_id": "rpt_xxx"
}
```

请求示例：

```json
{
    "name": "test.run",
    "arguments": {
        "test_types": ["swagger", "performance"],
        "swagger_file": "openapi.yaml",
        "duration_seconds": 30,
        "max_rate_per_second": 20
    }
}
```

### test.get_task

查询智能测试任务状态和详情。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `task_id` | string | 是 | 无 | 智能测试任务 ID |

响应结构：

```json
{
    "task_id": "test_xxx",
    "status": "completed",
    "progress": 100
}
```

### test.control

暂停、终止或重测智能测试任务。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `task_id` | string | 是 | 无 | 智能测试任务 ID |
| `action` | string enum | 是 | 无 | `pause`、`terminate`、`retry` |
| `reason` | string | 否 | 空 | 操作原因 |

响应结构：

```json
{
    "task_id": "test_xxx",
    "status": "paused"
}
```

### test.list_reports

查询智能测试历史报告。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `task_id` | string | 否 | 空 | 按任务过滤 |
| `limit` | integer | 否 | `20` | 返回数量，1 到 200 |

响应结构：

```json
{
    "items": [
        {
            "report_id": "rpt_xxx",
            "task_id": "test_xxx",
            "report_title": "智能测试报告 test_xxx"
        }
    ]
}
```

### test.deliver_report

将智能测试报告推送到钉钉/飞书或保存为云文档。

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `report_id` | string | 是 | 无 | 报告 ID |
| `delivery_type` | string enum | 是 | 无 | `robot_group`、`online_document`、`export_file` |
| `platform` | string enum | 是 | 无 | `dingtalk` 或 `feishu` |
| `corp_id` | string | 否 | 空 | 企业/应用标识 |
| `target` | string | 是 | 无 | 群 ID、目录或导出目标 |

响应结构：

```json
{
    "delivery_id": "del_xxx",
    "status": "delivered"
}
```

## 完整请求/响应示例

成功示例：

```json
{
    "name": "robot.send",
    "result": {
        "message_id": "msg_001"
    }
}
```

失败示例：

```json
{
    "error": "platform_disabled",
    "message": "平台未启用：feishu",
    "field": "platform",
    "active_platforms": ["dingtalk"],
    "trace_id": "trace-id"
}
```

SSE ready 事件：

```text
event: ready
data: {"version": "1.0.0"}
```

SSE 关机事件：

```text
event: server_shutdown
data: {"reason": "graceful_shutdown"}
```