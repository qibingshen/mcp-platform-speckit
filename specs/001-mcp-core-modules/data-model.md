# Data Model: 多平台MCP中控服务

**Phase**: 1 — 实体关系与数据模型  
**Date**: 2026-05-19  
**Feature**: 001-mcp-core-modules

---

## 实体关系概览

```
EnterpriseConfig (1) ──────────── (*) AuditLog
     │                                   │
     │ [关联 corp_id / feishu_app_id]     │
     │                                   │
     ├── (*) ReportTask ─────────────────┘ [target_id=task_id]
     │
     └── (*) ConversationSession (1) ──── (*) RobotMessage ─────── AuditLog [target_id=msg_id]

TokenCache (独立结构，内存 + APScheduler 刷新)
PlatformDoc（操作期临时数据结构，不持久化至数据库）
MCPInterfaceDocument（文档实体，不持久化）── (*) MCPToolContract ── (*) MCPParameter / MCPResponseExample
```

---

## 实体详细定义

### 0. MCPInterfaceDocument（接口文档实体）

**用途**: 描述当前对外 MCP Tool 合同的文档实体，不进入运行时数据库，用于开发、测试和对接方对齐。

**字段**:

| 字段 | 类型 | 说明 |
|---|---|---|
| `version` | string | 接口文档版本，当前为 `1.0.0` |
| `source_runtime` | string | 当前运行时来源：`mcp-platform/src/router/mcp_router.py` |
| `human_readable_path` | string | `mcp-platform/docs/mcp-api.md` |
| `machine_contract_path` | string | `specs/001-mcp-core-modules/contracts/mcp-tools.swagger.json` |
| `modules` | array | 文档操作类、报告生成类、机器人对话类 |

### 0.1 MCPToolContract（MCP Tool 合同）

**字段**:

| 字段 | 类型 | 说明 |
|---|---|---|
| `name` | string | Tool 名称，如 `document.create` |
| `module` | enum | `document` / `report` / `robot` |
| `description` | string | 功能描述 |
| `request_endpoint` | string | 固定为 `POST /mcp/tools/call` |
| `parameters` | array<MCPParameter> | 请求参数列表 |
| `response_schema` | object | 成功响应中的 `result` 结构 |
| `success_examples` | array<object> | 成功示例 |
| `failure_examples` | array<object> | 失败示例 |
| `platform_scope` | enum | `common` / `dingtalk_specific` / `feishu_specific` |

### 0.2 MCPParameter（Tool 参数）

**字段**:

| 字段 | 类型 | 说明 |
|---|---|---|
| `name` | string | 参数名 |
| `type` | string | JSON Schema 类型 |
| `required` | boolean | 是否必填 |
| `default` | any | 默认值，无默认时为 `null` |
| `enum` | array<string> | 枚举值，无枚举时为空 |
| `description` | string | 参数说明 |
| `platform_note` | string | 钉钉/飞书差异说明 |

### 0.3 MCPErrorContract（统一错误合同）

**字段**:

| 字段 | 类型 | 说明 |
|---|---|---|
| `http_status` | integer | HTTP 状态码 |
| `error` | string | 统一语义错误码 |
| `message` | string | 人类可读错误消息 |
| `payload` | object | 可选结构化上下文，如 `missing`、`allowed`、`active_platforms` |
| `trace_id` | string | 链路追踪 ID |

### 1. EnterpriseConfig（企业配置）

**用途**: 代表一个接入企业/租户的完整平台配置，运行时从 `config/config.yaml` 加载，缓存至内存。

**Pydantic 模型**:
```python
class DingTalkConfig(BaseModel):
    corp_id: str                   # 企业 corpId（唯一标识）
    app_type: Literal["internal", "isv"]   # 应用类型
    app_key: str                   # App Key（从环境变量注入）
    app_secret: SecretStr          # App Secret（SecretStr，禁止日志打印）
    agent_id: str                  # 应用 AgentId（机器人模块必填）
    default_space_id: str          # 默认知识库空间 ID
    archive_dir_path: str          # 文档归档根目录路径
    robot_webhook_token: SecretStr | None = None  # Webhook 签名 Token
    # ISV 模式额外字段
    suite_key: str | None = None
    suite_secret: SecretStr | None = None

class FeishuConfig(BaseModel):
    feishu_app_type: Literal["internal", "isv"]
    feishu_app_id: str
    feishu_app_secret: SecretStr
    feishu_verification_token: SecretStr  # 事件订阅验签
    feishu_encrypt_key: SecretStr | None = None
    feishu_default_space_id: str
    feishu_archive_dir_path: str
    feishu_bot_app_id: str
    # ISV 模式额外字段
    feishu_suite_key: str | None = None
    feishu_suite_secret: SecretStr | None = None

class AppConfig(BaseModel):
    dingtalk: list[DingTalkConfig] = []
    feishu: list[FeishuConfig] = []
    global_settings: GlobalSettings
```

**存储**: 仅内存（服务启动时从 YAML 解析），不写入数据库。密钥字段使用 `SecretStr` 防止日志泄露。

**多企业索引**: `corp_id → DingTalkConfig`、`feishu_app_id → FeishuConfig`，运行时构建为字典加速查找。

---

### 2. TokenCache（Token 缓存）

**用途**: 缓存钉钉 / 飞书各企业的访问令牌，APScheduler 后台定时刷新。

**内存数据结构**:
```python
@dataclass
class TokenEntry:
    access_token: str
    expires_at: datetime    # 过期时间戳（UTC）
    platform: Literal["dingtalk", "feishu"]
    tenant_key: str         # corp_id（钉钉）/ feishu_app_id（飞书）
    refreshed_at: datetime  # 最近一次刷新时间

# 全局 Token 池（线程安全使用 asyncio.Lock）
_token_pool: dict[str, TokenEntry] = {}  # key = f"{platform}:{tenant_key}"
```

**刷新触发**: APScheduler 每 100 分钟执行一次，强制刷新所有企业 Token（无论当前是否过期）。请求路径若检测到 Token 即将过期（< 5 分钟）立即触发补偿刷新。

---

### 3. PlatformDoc（文档操作数据结构）

**用途**: 跨平台统一的文档操作响应/参数结构，在 Service 层和 Tool 层流转，不持久化。

```python
@dataclass
class PlatformDoc:
    platform: Literal["dingtalk", "feishu"]
    doc_id: str             # 平台文档 ID（不可变）
    space_id: str           # 所属空间/知识库 ID
    dir_path: str           # 目录路径
    title: str
    doc_type: Literal["doc", "sheet", "mindnote", "file"]
    created_at: datetime
    last_modified_at: datetime
    created_by: str         # 用户 ID（平台 user_id）
    url: str                # 文档直链（仅内部使用，禁止输出至外部话术）
```

---

### 4. ReportTask（报告生成任务）

**用途**: 记录一次报告生成请求的完整执行状态，支持异步查询。

**ORM 模型** (`models/report_task.py`):
```python
class ReportTask(Base):
    __tablename__ = "report_tasks"

    task_id: Mapped[str]          # UUID4，主键
    platform: Mapped[str]          # "dingtalk" | "feishu"
    corp_id: Mapped[str]           # 所属企业
    template_id: Mapped[str]       # 报告模板 ID
    data_source_type: Mapped[str]  # "local_file" | "http_api" | "dingtalk_form"
    data_source_config: Mapped[dict]  # JSON，数据源参数（脱敏存储，去掉密钥）
    target_dir_path: Mapped[str]   # 文档归档路径
    report_title: Mapped[str]
    status: Mapped[str]            # "pending" | "processing" | "completed" | "failed"
    output_doc_id: Mapped[str | None]  # 成功后填充
    error_code: Mapped[str | None]     # 失败错误码
    error_message: Mapped[str | None]
    triggered_by: Mapped[str]      # 触发来源（"mcp:user" / "scheduler:daily-job"）
    trace_id: Mapped[str]          # 关联 audit_logs.trace_id
    created_at: Mapped[datetime]
    started_at: Mapped[datetime | None]
    completed_at: Mapped[datetime | None]
```

**状态机**:
```
pending → processing → completed
pending → processing → failed
```

**索引**: `(corp_id, status, created_at)`（查询各企业处理中任务），`(task_id)`（主键）。

---

### 5. ConversationSession（对话会话）

**用途**: 记录机器人与用户的多轮对话上下文，支持 FSM 参数收集。

**ORM 模型** (`models/conversation.py`):
```python
class ConversationSession(Base):
    __tablename__ = "conversation_sessions"

    session_id: Mapped[str]        # f"{platform}:{group_id}:{user_id}"，主键
    platform: Mapped[str]          # "dingtalk" | "feishu"
    corp_id: Mapped[str]           # 所属企业
    group_id: Mapped[str]          # 群 ID（无群时 = user_id）
    user_id: Mapped[str]           # 用户 ID
    current_intent: Mapped[str | None]  # 当前 FSM 意图（指令名称）
    fsm_state: Mapped[str | None]       # FSM 状态名称
    collected_params: Mapped[dict]      # 已收集的操作参数（JSON）
    current_turns: Mapped[int]          # 当前轮次计数
    started_at: Mapped[datetime]
    last_active_at: Mapped[datetime]
```

**会话 ID 派生规则**: `session_id = f"{platform}:{group_id}:{user_id}"`，群聊消息 `group_id = 群 chatId`，单聊 `group_id = user_id`。

**保留策略**: `last_active_at < now() - conversation_retention_days` 时由定时任务清理。

**v1 内存 FSM 状态**: `collected_params` 和 `fsm_state` 在内存中实时维护（`Dict[session_id, FSMState]`），数据库记录为持久化快照（在会话关闭或达到最大轮次时写入）。

---

### 6. RobotMessage（机器人消息记录）

**ORM 模型** (`models/conversation.py`):
```python
class RobotMessage(Base):
    __tablename__ = "robot_messages"

    message_id: Mapped[str]        # 平台原始消息 ID（或 UUID4）
    session_id: Mapped[str]        # 外键 → conversation_sessions.session_id
    platform: Mapped[str]
    corp_id: Mapped[str]
    group_id: Mapped[str]
    sender_id: Mapped[str]
    content: Mapped[str]           # 消息文本（脱敏：禁止记录密码等敏感内容）
    direction: Mapped[str]         # "inbound"（用户发给机器人）| "outbound"（机器人回复）
    matched_command: Mapped[str | None]  # 匹配到的指令名称
    execution_result: Mapped[str | None] # 指令执行结果摘要
    speech_channel: Mapped[str | None]   # "internal" | "external"（使用的话术渠道）
    timestamp: Mapped[datetime]
```

**索引**: `(session_id, timestamp)`，`(corp_id, timestamp DESC)`。

---

### 7. AuditLog（审计日志）

**用途**: 操作留痕，100% 追加写入，禁止修改和删除（保留 `audit_log_retention_days` 天后由运维手动清理）。

**ORM 模型** (`models/audit_log.py`):
```python
class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        # 数据库级防篡改：仅允许 INSERT，无 UPDATE/DELETE 权限
    )

    log_id: Mapped[str]         # UUID4，主键
    timestamp: Mapped[datetime] # 事件发生时间（UTC，毫秒精度）
    level: Mapped[str]          # "INFO" | "WARN" | "ERROR"
    module: Mapped[str]         # "doc" | "report" | "robot" | "auth" | "webhook"
    platform: Mapped[str]       # "dingtalk" | "feishu" | "system"
    corp_id: Mapped[str]        # 企业标识（system 级操作填 "system"）
    trace_id: Mapped[str]       # 请求追踪 ID，贯穿全链路
    operation_type: Mapped[str] # 操作类型（CREATE_DOC / GENERATE_REPORT 等）
    target_id: Mapped[str | None]   # 操作对象 ID（doc_id / task_id / message_id）
    result: Mapped[str]         # "success" | "failure" | "partial"
    operator_id: Mapped[str | None] # 调用方用户/服务标识
    payload: Mapped[dict]       # 结构化 JSON 详情（脱敏处理）
    error_code: Mapped[str | None]  # 失败时的统一错误码
    duration_ms: Mapped[int | None] # 操作耗时（毫秒）
```

**结构化 JSON 日志样例**:
```json
{
  "log_id": "0190a234-...",
  "timestamp": "2026-05-19T10:00:00.123Z",
  "level": "INFO",
  "module": "doc",
  "platform": "dingtalk",
  "corp_id": "ding1234xxx",
  "trace_id": "tr-abc123",
  "operation_type": "CREATE_DOC",
  "target_id": "doc_xyz789",
  "result": "success",
  "operator_id": "mcp-caller:admin",
  "payload": {
    "title": "2026-05 日报",
    "space_id": "sp_123",
    "dir_path": "/reports/daily/"
  },
  "duration_ms": 1230
}
```

**防篡改实现**:
- PostgreSQL：数据库用户仅有 `INSERT` 权限于 `audit_logs` 表，禁止 `UPDATE`/`DELETE`
- SQLite（本地）：通过 ORM 层拦截器（`before_flush` event）阻断对 `AuditLog` 实例的修改操作
- 日志文件备份：结构化日志同时写入 `jsonl` 文件（`logs/audit/YYYY-MM-DD.jsonl`），供离线审计

---

## 数据库 Schema 迁移策略

- **工具**: Alembic（SQLAlchemy 官方迁移工具）
- **初始化**: `alembic upgrade head` 在容器启动脚本中自动执行
- **版本文件**: `migrations/versions/*.py`，每次 schema 变更生成新版本
- **不可逆操作**: `audit_logs` 表禁止 `downgrade` 删除（历史数据保护）

---

## 操作类型枚举（AuditLog.operation_type）

| 域 | 操作类型 | 说明 |
|---|---|---|
| doc | `CREATE_DOC` | 创建文档 |
| doc | `EDIT_DOC_PARAGRAPH` | 编辑段落 |
| doc | `INSERT_DOC_TABLE` | 插入表格 |
| doc | `SET_DOC_PERMISSION` | 设置文档权限 |
| doc | `MOVE_DOC` | 移动文档 |
| doc | `EXPORT_DOC` | 导出文档（单篇）|
| doc | `EXPORT_DOC_BATCH` | 批量导出 |
| report | `GENERATE_REPORT` | 报告生成请求 |
| report | `REPORT_COMPLETED` | 报告生成完成 |
| report | `REPORT_FAILED` | 报告生成失败 |
| robot | `RECEIVE_MSG` | 接收用户消息 |
| robot | `SEND_MSG` | 机器人发送消息 |
| robot | `CMD_MATCHED` | 指令匹配成功 |
| robot | `CMD_UNRECOGNIZED` | 指令未识别 |
| auth | `TOKEN_REFRESH` | Token 刷新 |
| auth | `TOKEN_REFRESH_FAILED` | Token 刷新失败 |
| webhook | `WEBHOOK_RECEIVED` | Webhook 事件接收 |
| webhook | `WEBHOOK_DUPLICATE` | 重复事件（幂等过滤）|
