# Research: 多平台MCP中控服务

**Phase**: 0 — 技术选型与未知项解析  
**Date**: 2026-05-19  
**Feature**: 001-mcp-core-modules

---

## R1：MCP Python SDK 选型

**Decision**: 使用 `mcp`（Model Context Protocol 官方 Python SDK，Anthropic 发布）

**Rationale**:
- 官方 SDK 提供完整的 Tool 定义、JSON Schema 自动生成、MCP 错误响应标准格式
- 原生支持 HTTP + SSE 传输层（`mcp.server.fastmcp`），与 FastAPI 集成无缝
- Tool Schema 通过 Pydantic v2 模型自动生成，保证 JSON Schema Draft-07 合规
- 协议升级随 SDK 版本自动跟进，无需手动维护协议格式

**Alternatives Considered**:
- 手写 HTTP + SSE 端点（拒绝）：重复实现 MCP 协议格式，维护成本高
- `fastmcp`（第三方）：已被官方 SDK 吸收，无需单独使用

**Version Lock**: `mcp>=1.0.0,<2.0.0`（在 `pyproject.toml` 锁定 major 版本）

---

## R2：钉钉 SDK 选型

**Decision**: `dingtalk-sdk`（官方 REST API 封装）+ `dingtalk-stream`（事件流 / 机器人消息接收）

**Rationale**:
- `dingtalk-sdk` 覆盖文档 API、权限 API、表单 API，所有接口均使用官方签名机制
- `dingtalk-stream` 是钉钉官方推荐的机器人事件接收方案，替代旧版 Webhook 轮询
- 两者均由钉钉官方维护，与开放平台 API 生命周期同步

**Token 刷新策略**:
- `internal` 模式：`corpAccessToken` 有效期 2 小时，在过期前 10 分钟由后台 APScheduler 任务主动刷新
- `isv` 模式：使用 `suite_ticket`（定时推送）换取 `suiteAccessToken`，再换各企业 `corpAccessToken`；Suite Ticket 由钉钉服务器定时推送至 Webhook 端点，需持久化保存

**Alternatives Considered**:
- 直接调用钉钉 HTTP API（无 SDK）：拒绝，违反宪法原则 II（官方 SDK 优先）

---

## R3：飞书 SDK 选型

**Decision**: `lark-oapi`（飞书官方 Python SDK，lark-oapi PyPI 包）

**Rationale**:
- 飞书唯一官方 Python SDK，覆盖文档（知识库）、机器人、消息、权限全套 API
- 支持 `internal`（App ID + App Secret）和 `isv`（Suite 套件）两种鉴权模式
- 提供事件订阅回调验证（Verification Token + AES 加密解密），与 FR-G006 要求一致

**Token 刷新策略**:
- `internal` 模式：`tenant_access_token` 有效期 2 小时，APScheduler 在过期前 10 分钟主动刷新
- `isv` 模式：`app_access_token`（基于 app_ticket）+ `tenant_access_token`（基于 app_access_token + tenant_key），app_ticket 由飞书服务器定时推送

**Alternatives Considered**:
- 手动请求飞书 API：拒绝，增加维护成本且无官方鉴权封装

---

## R4：数据库存储选型

**Decision**: SQLAlchemy 2.x ORM + SQLite（本地开发）/ PostgreSQL（生产）+ Alembic 迁移

| 用途 | 表 | 存储特性 |
|---|---|---|
| 审计日志（AuditLog）| `audit_logs` | 追加写入，禁止 UPDATE/DELETE |
| 报告任务状态（ReportTask）| `report_tasks` | 可读写，状态流转 |
| 对话会话（ConversationSession）| `conversation_sessions` | 读写，90 天 TTL |
| 机器人消息（RobotMessage）| `robot_messages` | 追加写入，90 天 TTL |

**Rationale**:
- SQLite 本地开发零依赖，PostgreSQL 生产高并发写入；SQLAlchemy 统一接口无需修改业务代码
- AuditLog MUST 为追加写入模式（宪法原则 IV），通过数据库层 BEFORE UPDATE/DELETE 触发器或 ORM 拦截实现

**会话上下文（v1）**: 存储于服务内存（`Dict[session_id, FSMState]`），服务重启清空。v2 规划迁移至 Redis。

**Alternatives Considered**:
- Redis 做所有存储（拒绝）：审计日志需要持久化和不可篡改保证，Redis 不适合
- 纯文件日志（拒绝）：无法支持结构化查询（按 corp_id、trace_id 过滤）

---

## R5：双平台错误码统一映射策略

**Decision**: 三层错误码体系

```
Layer 1 — HTTP 状态码（面向 MCP 协议调用方）
  400 Bad Request        → 参数缺失/格式错误（含 platform 必填校验）
  401 Unauthorized       → MCP API Key 无效或缺失
  403 Forbidden          → 权限不足（admin/operator/reader 校验失败）
  404 Not Found          → 文档不存在 / 空间不存在
  429 Too Many Requests  → 平台 API 限流（退避重试耗尽后透传）
  500 Internal Server Error → 未预期异常

Layer 2 — MCP 错误响应体（error / code / message / platform）
  {
    "error": "permission_denied",     # 语义错误码（snake_case）
    "code": "DINGTALK_403_DOC_PERM",  # 平台原始错误码前缀
    "message": "...",                 # 人类可读描述
    "platform": "dingtalk",           # 来源平台
    "trace_id": "..."                 # 关联审计日志
  }

Layer 3 — 平台原始错误码映射表（adapters/dingtalk/errors.py / adapters/feishu/errors.py）
```

| 钉钉错误码 | 飞书错误码 | 统一语义码 | HTTP 状态 |
|---|---|---|---|
| 60011（无权限）| 99991400（无权限）| `permission_denied` | 403 |
| 40014（文档不存在）| 1001001（空间不存在）| `resource_not_found` | 404 |
| 90018（限流）| 99991663（限流）| `rate_limit_exceeded` | 429 |
| 50001（内部错误）| 99991663+（服务错误）| `platform_internal_error` | 502 |

**Rationale**: 统一错误码使 MCP 调用方无需了解平台差异，符合宪法原则 I（协议标准化）和原则 III（能力边界分层）。

---

## R6：HTTP + SSE 架构设计

**Decision**: FastAPI + `sse-starlette`（SSE 服务端推送）

**架构**:
```
MCP 客户端
  │
  ├── POST /mcp/call          → MCP Tool 调用（同步返回或立即返回 task_id）
  ├── GET  /mcp/events        → SSE 事件流（订阅异步任务完成通知）
  ├── POST /webhook/dingtalk/events  → 钉钉事件回调（HMAC 校验）
  ├── POST /webhook/feishu/events   → 飞书事件回调（Verification Token + AES）
  ├── GET  /health            → 全局健康检查
  ├── GET  /health/dingtalk   → 钉钉平台健康（SDK 连接 + Token 有效性）
  ├── GET  /health/feishu     → 飞书平台健康（SDK 连接 + Token 有效性）
  └── GET  /ready             → 就绪检查（数据库可达 + 至少一个平台已初始化）
```

**SSE 多客户端广播**: 使用 `asyncio.Queue` 每个 SSE 连接一个队列；Webhook 事件和异步任务完成时广播至所有订阅队列。最大并发 SSE 连接数通过 `max_sse_connections` 配置（默认 50）。

**幂等性（FR-A010）**: 使用 `event_id` 去重，写入 `processed_event_ids` 内存集合（LRU，容量 10,000）；服务重启后历史幂等状态清空（可接受，Webhook 重复概率极低）。

---

## R7：Token 刷新后台任务设计

**Decision**: APScheduler（AsyncIOScheduler），服务启动时注册平台 Token 刷新 Job

| Job 名称 | 周期 | 触发条件 | 说明 |
|---|---|---|---|
| `dingtalk_token_refresh` | 每 100 分钟 | 服务启动后立即首次执行 | 刷新钉钉 corpAccessToken，刷新失败记录 ERROR 日志 |
| `feishu_token_refresh` | 每 100 分钟 | 服务启动后立即首次执行 | 刷新飞书 tenant_access_token |
| `conversation_cleanup` | 每 24 小时 | 服务启动 1 小时后 | 清理超过保留天数的对话记录 |

**多企业处理**: 每个企业配置节独立 Job，Job ID 格式：`{platform}_token_{corp_id}`。

---

## R8：报告生成异步任务设计

**Decision**: Python `asyncio.create_task` + `ReportTask` 数据库记录

**流程**:
```
1. report_generate Tool 调用入口
2. 同步校验（数据源连通性 ping，≤ 2s）
3. 创建 ReportTask 记录（status=pending），返回 task_id
4. asyncio.create_task 启动后台生成任务
5. 超时检测（60s 阈值）：
   - 60s 内完成 → 更新 task status=completed，SSE 推送结果
   - 超 60s → 转为异步任务，立即返回 task_id，完成后 SSE + 机器人通知
6. 失败 → status=failed，SSE 推送错误详情
```

**数据源 ping 策略**:
- `local_file`：检查文件路径是否存在且可读
- `http_api`：HEAD 请求，超时 2s
- `dingtalk_form`：调用表单 API 获取表单元数据，超时 2s

---

## R9：配置热加载设计

**Decision**: 机器人话术（`speech/`）和指令规则（`robot_commands.yaml`）支持热加载，无需重启

**实现**:
- 使用 `watchdog` 监听 `config/speech/` 和 `config/robot_commands.yaml` 文件变更
- 文件变更事件触发 `CommandRegistry.reload()` 和 `SpeechLoader.reload()`
- 加载过程加 `asyncio.Lock`，防止加载中途被并发读取

**不支持热加载的配置**:
- `config/config.yaml`（企业密钥、平台 SDK 配置）：变更需重启服务，以确保 SDK 重新初始化

---

## R10：部署三模式对比

| 模式 | 启动命令 | 配置注入 | 日志输出 | 适用场景 |
|---|---|---|---|---|
| **本地调试** | `uvicorn src.main:app --reload` | `.env` 文件 | stdout（彩色） | 开发者本机调试 |
| **服务常驻** | `systemd` / `supervisord` + `gunicorn -k uvicorn.workers.UvicornWorker` | 环境变量 | JSON 文件日志 | 物理机 / VM 长驻 |
| **容器部署** | `docker compose up` | `docker-compose.yml` env 节 | JSON stdout → 日志平台 | K8s / Docker Swarm |

**Dockerfile 要点**:
- 基础镜像：`python:3.11-slim`
- 多阶段构建（builder + runtime），运行时镜像不含构建工具
- 非 root 用户运行（`USER appuser`）
- HEALTHCHECK 指令调用 `/health` 端点

---

## R11：MCP 接口文档标准化策略

**Decision**: 新增 `mcp-platform/docs/mcp-api.md` 作为人工阅读的权威接口文档，并新增 `specs/001-mcp-core-modules/contracts/mcp-tools.swagger.json` 作为机器可读的类 Swagger 合同。

**Rationale**:
- 当前实现以 `POST /mcp/tools/call` 承载所有 Tool 调用，传统 OpenAPI path-per-operation 不完全适配；因此使用 OpenAPI-like 外壳描述 HTTP 入口，并通过 `x-mcp-tools` 扩展列出 MCP Tool 级合同。
- Markdown 文档便于开发、测试和对接方阅读，适合写清参数必填性、默认值、响应结构、成功/失败示例和平台差异。
- JSON 合同适合后续自动校验、生成测试夹具或与 CI 做 schema drift 检查。
- 文档来源以当前 `mcp-platform/src/router/mcp_router.py` 中 `TOOLS` 与 `_dispatch` 返回结构为准，避免沿用旧版 contracts 中的 `doc_create` / `report_generate` 命名导致误导。

**Alternatives considered**:
- 仅更新 README：拒绝。README 适合作为入口，不适合承载完整 Swagger-like 规格。
- 仅维护 JSON Schema：拒绝。缺少人类可读的错误码说明、平台差异和示例。
- 改造成标准 OpenAPI 每 Tool 一个 path：拒绝。会虚构运行时不存在的 REST path，违反“不改业务逻辑、不引入私有协议偏差”的约束。

**Contract source of truth**:
- Human-readable: `mcp-platform/docs/mcp-api.md`
- Machine-readable: `specs/001-mcp-core-modules/contracts/mcp-tools.swagger.json`
- Runtime source: `mcp-platform/src/router/mcp_router.py`
