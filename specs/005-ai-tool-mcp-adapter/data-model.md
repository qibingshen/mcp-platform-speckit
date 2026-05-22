# Data Model: 通用化 AI 工具 MCP 接入适配

**Feature**: 005-ai-tool-mcp-adapter  
**Date**: 2026-05-22

## Entity: AIClientProfile

表示一个外部 AI 客户端、工具系列或默认未知客户端档案。

| Field | Type | Required | Description |
|---|---|---:|---|
| client_id | string | yes | 客户端唯一标识，配置内唯一 |
| display_name | string | yes | 运维可读名称 |
| client_type | enum | yes | `ide_assistant` / `local_cli` / `desktop_app` / `web_agent` / `automation_agent` / `unknown` |
| tool_family | string | yes | 工具系列，例如 `copilot`、`codex`、`claude_code`、`cursor`、`generic_mcp` |
| vendor | string | no | 厂商或来源 |
| enabled | boolean | yes | 是否启用接入 |
| connection_modes | string[] | yes | 支持的连接方式：`http` / `sse` / `stdio_bridge` / `web` / `ide` |
| protocol_versions | string[] | yes | 支持的 MCP 或兼容协议版本 |
| default_policy_id | string | yes | 默认权限策略 |
| adapter_rule_id | string | yes | 默认协议适配规则 |
| created_at | datetime | yes | 创建时间 |
| updated_at | datetime | yes | 更新时间 |

**Validation Rules**:
- `client_id` 必须唯一，不允许空字符串。
- `unknown` 客户端必须绑定最小权限策略。
- 禁用的客户端不能完成握手和工具调用。
- `protocol_versions` 至少包含一个受支持版本。

**Relationships**:
- 一个 `AIClientProfile` 关联一个默认 `ClientAccessPolicy`。
- 一个 `AIClientProfile` 关联一个 `ProtocolAdapterRule`。
- 一个 `AIClientProfile` 可产生多条 `AIClientInvocationRecord`。

## Entity: ProtocolAdapterRule

表示协议层差异化适配规则，仅处理握手、鉴权来源、请求解析、参数转换、结果封装和错误格式。

| Field | Type | Required | Description |
|---|---|---:|---|
| rule_id | string | yes | 规则唯一标识 |
| rule_name | string | yes | 规则名称 |
| match_conditions | object | yes | 匹配条件，如 Header、clientInfo、协议版本、连接路径、User-Agent 特征 |
| handshake_mode | enum | yes | `mcp_initialize` / `token_header` / `signed_header` / `anonymous_limited` |
| auth_extractors | object | yes | 鉴权信息提取规则 |
| request_decoders | object | yes | 请求数据解码规则 |
| parameter_mappings | object | yes | 外部字段到内部 `arguments` 的映射 |
| response_wrappers | object | yes | 内部结果到客户端期望响应的封装规则 |
| error_mappings | object | yes | 统一错误到客户端错误结构的映射 |
| version_policy_id | string | yes | 版本兼容策略 |
| enabled | boolean | yes | 是否启用 |

**Validation Rules**:
- 规则不得包含业务执行逻辑。
- 参数映射只能映射到已开放能力 schema 中存在的字段。
- 错误映射不得暴露内部密钥、堆栈和敏感配置。

## Entity: ClientAccessPolicy

表示工具类别、单独工具、能力分组和频次限制的组合管控策略。

| Field | Type | Required | Description |
|---|---|---:|---|
| policy_id | string | yes | 策略唯一标识 |
| policy_name | string | yes | 策略名称 |
| applies_to_client_types | string[] | yes | 适用客户端类型 |
| applies_to_client_ids | string[] | no | 适用单独工具标识 |
| allowlist | string[] | no | 允许的客户端或来源 |
| denylist | string[] | no | 禁止的客户端或来源 |
| allowed_capability_groups | string[] | yes | 允许能力分组 |
| denied_capabilities | string[] | no | 明确禁止能力 |
| side_effect_policy | enum | yes | `deny` / `allow` / `require_explicit_permission` |
| rate_limits | object | yes | 按客户端、能力和窗口配置的限流规则 |
| enabled | boolean | yes | 是否启用 |

**Validation Rules**:
- 命中黑名单优先级高于白名单。
- 高风险能力默认需要显式授权。
- 空允许能力集合表示不可调用业务能力。
- 限流窗口必须大于 0。

## Entity: CapabilityExposure

表示一个对外开放给 AI 客户端发现和调用的业务能力描述。

| Field | Type | Required | Description |
|---|---|---:|---|
| capability_name | string | yes | 对外能力名称，与 MCP Tool 名称一致 |
| capability_group | enum | yes | `document` / `report` / `robot` / `swagger` / `cli` / `test` / `delivery` |
| description | string | yes | 中文能力说明 |
| input_schema | object | yes | JSON Schema Draft-07 入参契约 |
| output_schema | object | no | 结果概要契约 |
| risk_level | enum | yes | `low` / `medium` / `high` / `critical` |
| side_effects | string[] | yes | 可能产生的副作用 |
| enabled | boolean | yes | 是否对 AI 客户端开放 |

**Validation Rules**:
- 所有开放能力必须包含 `name`、`description`、`inputSchema`。
- 有副作用能力必须声明风险等级和副作用说明。
- 禁用能力不得出现在外部 AI 客户端能力清单中。

## Entity: AIClientSession

表示一次 AI 客户端连接或握手后的会话上下文。

| Field | Type | Required | Description |
|---|---|---:|---|
| session_id | string | yes | 会话唯一标识 |
| client_id | string | yes | 识别出的客户端标识 |
| client_type | string | yes | 客户端类型 |
| connection_mode | string | yes | 连接方式 |
| protocol_version | string | yes | 协议版本 |
| authenticated | boolean | yes | 是否认证通过 |
| auth_subject | string | no | 鉴权主体 |
| started_at | datetime | yes | 会话开始时间 |
| last_seen_at | datetime | yes | 最近活跃时间 |
| status | enum | yes | `active` / `expired` / `rejected` / `closed` |
| reject_reason | string | no | 拒绝原因 |

**State Transitions**:
- `active` → `expired`: 超过会话空闲时间。
- `active` → `closed`: 客户端断开或服务优雅关闭。
- `active` → `rejected`: 后续权限或版本校验失败并终止会话。
- `rejected` 为终态。

## Entity: AIClientInvocationRecord

表示一次外部 AI 工具调用，支撑审计、统计和问题排查。

| Field | Type | Required | Description |
|---|---|---:|---|
| invocation_id | string | yes | 调用唯一标识 |
| trace_id | string | yes | 全链路追踪 ID |
| session_id | string | no | 关联会话 |
| client_id | string | yes | 客户端标识 |
| client_type | string | yes | 客户端类型 |
| tool_family | string | yes | 工具系列 |
| connection_mode | string | yes | 连接方式 |
| protocol_version | string | yes | 协议版本 |
| capability_name | string | yes | 调用能力 |
| capability_group | string | yes | 能力分组 |
| request_status | enum | yes | `accepted` / `rejected` / `rate_limited` / `failed` / `succeeded` |
| started_at | datetime | yes | 调用开始时间 |
| finished_at | datetime | no | 调用结束时间 |
| duration_ms | integer | no | 调用耗时 |
| error_code | string | no | 错误码 |
| error_message | string | no | 脱敏错误说明 |
| request_summary | object | no | 脱敏请求摘要 |
| response_summary | object | no | 脱敏响应摘要 |

**Validation Rules**:
- 记录必须追加写入，禁止更新业务历史含义；状态修正只能通过补充事件或受控字段完成。
- 请求与响应摘要必须脱敏。
- `client_type`、`capability_group`、`started_at` 必须可索引用于分类统计。

## Entity: ClientUsageAggregate

表示按客户端类型、单独工具、能力和时间窗口聚合后的统计视图或缓存。

| Field | Type | Required | Description |
|---|---|---:|---|
| aggregate_id | string | yes | 聚合记录标识 |
| time_bucket | datetime | yes | 统计时间窗口 |
| client_type | string | yes | 客户端类型 |
| client_id | string | no | 单独工具标识 |
| capability_group | string | no | 能力分组 |
| capability_name | string | no | 能力名称 |
| total_count | integer | yes | 总调用次数 |
| success_count | integer | yes | 成功次数 |
| failure_count | integer | yes | 失败次数 |
| rate_limited_count | integer | yes | 限流次数 |
| p95_duration_ms | integer | no | P95 耗时 |

**Validation Rules**:
- 聚合数据必须可由 `AIClientInvocationRecord` 重建。
- 统计窗口粒度至少支持按小时和按天查询。
