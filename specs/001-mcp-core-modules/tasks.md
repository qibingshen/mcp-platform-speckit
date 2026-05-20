# Tasks: 多平台MCP中控服务（钉钉 + 飞书）

**Feature Branch**: `001-mcp-core-modules`  
**Generated**: 2026-05-19  
**Input**: spec.md, plan.md, data-model.md, contracts/doc_tools.json, contracts/report_tools.json, contracts/robot_tools.json, research.md, quickstart.md

**Project Root**: `mcp-platform/`  
**Source Root**: `mcp-platform/src/`  
**Test Root**: `mcp-platform/tests/`

---

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: 可并行执行（涉及不同文件，无未完成任务依赖）
- **[US1/US2/US3]**: 对应用户故事标签
- 所有任务描述含精确文件路径

---

## Phase 1: Setup — 项目基础骨架搭建（优先级方向 1）

**目标**: 初始化项目骨架、依赖声明、目录结构、配置模板、基础运行容器

**无依赖，立即可启动**

- [x] T001 创建 `mcp-platform/` 项目根目录，初始化 `pyproject.toml`（Python 3.11+，依赖 fastapi, uvicorn[standard], mcp, pydantic>=2, sqlalchemy, alembic, pyyaml, python-dotenv, httpx, structlog, apscheduler, dingtalk-sdk, dingtalk-stream, lark-oapi, pytest, pytest-asyncio）
- [x] T002 创建完整 `src/` 包结构：`src/__init__.py` + 各子包（`core/`, `ports/`, `adapters/dingtalk/`, `adapters/feishu/`, `adapters/mock/`, `models/`, `storage/`, `services/`, `tools/`, `router/`, `fsm/`, `data_sources/`, `health/`），每个子目录创建空 `__init__.py` 文件于 `mcp-platform/src/`
- [x] T003 [P] 创建 `mcp-platform/config/config.yaml.example`，包含钉钉、飞书、全局运行时配置节的完整示例，配合 spec.md 全局配置项表（含 `sse_max_connections`、`graceful_shutdown_timeout_sec`、`data_cleanup_enabled`、`admin_user_ids`）
- [x] T004 [P] 创建 `mcp-platform/config/robot_commands.yaml`，包含指令定义表中全部8条共享指令（`/新建文档`、`/生成日报`、`/生成周报`、`/生成报告`、`/批量导出`、`/设置权限`、`/状态`、`/帮助`）及权限级别与匹配模式
- [x] T005 [P] 创建 `mcp-platform/config/templates/tpl_daily.yaml`、`tpl_project.yaml`、`tpl_stats.yaml`，定义各模板的固定分段结构、字段映射规则和文档命名规范（参照 spec.md 内置报告模板结构表）
- [x] T006 [P] 创建 `mcp-platform/config/speech/internal.yaml` 和 `external.yaml`，分别定义内部话术和外部话术文案模板（机器人回复用，外部话术禁止含内部 URL/员工信息）
- [x] T007 [P] 创建 `mcp-platform/.env.example`，包含所有环境变量（`DINGTALK_APP_TYPE`、`DINGTALK_CORP_ID`、`DINGTALK_APP_KEY`、`DINGTALK_APP_SECRET`、`FEISHU_APP_TYPE`、`FEISHU_APP_ID`、`FEISHU_APP_SECRET`、`FEISHU_VERIFICATION_TOKEN`、`DATABASE_URL`、`LOG_LEVEL` 等），密钥字段加注释说明禁止提交 Git
- [x] T008 [P] 创建 `mcp-platform/alembic.ini` 和 `mcp-platform/migrations/env.py`，配置 SQLAlchemy target_metadata，支持 `DATABASE_URL` 环境变量覆盖（SQLite 开发 / PostgreSQL 生产）
- [x] T009 创建 `mcp-platform/src/main.py` 骨架，包含 FastAPI app 初始化、lifespan 上下文管理器（用于启动/关闭钩子）、router 占位注册和 uvicorn 启动入口
- [x] T010 [P] 创建 `mcp-platform/Dockerfile`（多阶段构建：builder 安装依赖，runtime 非 root 用户运行 uvicorn）
- [x] T011 [P] 创建 `mcp-platform/docker-compose.yml`，包含 app 服务（挂载 `.env` + `config/`）和 db 服务（PostgreSQL）
- [x] T012 [P] 配置 `mcp-platform/pyproject.toml` 中 ruff linting 规则和 pytest 测试路径（`testpaths = ["tests"]`，`asyncio_mode = "auto"`）

**Checkpoint**: 项目骨架就绪，可执行 `poetry install` 和 `poetry run uvicorn src.main:app` 启动空服务

---

## Phase 2: Foundational — 核心基础设施（优先级方向 2 + 3 + 9 基础部分）

**目标**: 配置模块、双平台鉴权封装、三大抽象接口、数据库模型与存储层

**⚠️ 关键**: 所有用户故事的实现均依赖本阶段完成

### 2A: 统一配置模块

- [x] T013 实现 `DingTalkConfig`（含 `app_type`/`corp_id`/`app_key`/`app_secret: SecretStr`/ISV 字段）和 `FeishuConfig`（含 `feishu_app_type`/`feishu_app_id`/`feishu_app_secret: SecretStr`/`feishu_verification_token: SecretStr`/`feishu_encrypt_key`/ISV 字段）Pydantic v2 模型于 `mcp-platform/src/core/config.py`
- [x] T014 实现 `GlobalSettings` Pydantic 模型（含 spec.md 全局配置项表所有字段及默认值）于 `mcp-platform/src/core/config.py`
- [x] T015 实现 `AppConfig` 顶层聚合模型（`dingtalk: list[DingTalkConfig]`，`feishu: list[FeishuConfig]`，`global_settings: GlobalSettings`）和 `load_config()` 函数（YAML 加载 + 环境变量覆盖）于 `mcp-platform/src/core/config.py`
- [x] T016 实现启动配置完整性校验（FR-G009）：必填项缺失时以非零退出码退出并输出 `{"startup_error":"missing_config","missing_fields":[...]}` 结构化错误；SecretStr 字段若原样为环境变量名字符串输出 `WARN` 日志；ISV 条件必填项仅在 `app_type=isv` 时参与校验，于 `mcp-platform/src/core/config.py`

### 2B: 双平台授权封装（优先级方向 2）

- [x] T017 实现 `DingTalkAuthService`（`internal` 模式：corp_id + app_key/secret → access_token；`isv` 模式：Suite Key/Secret + Suite Ticket → 企业 Token；封装重试和错误映射）于 `mcp-platform/src/adapters/dingtalk/auth.py`
- [x] T018 实现 `FeishuAuthService`（`internal` 模式：app_id + app_secret → tenant_access_token；`isv` 模式：Suite Key/Secret → 企业 Token；与钉钉策略对称）于 `mcp-platform/src/adapters/feishu/auth.py`
- [x] T019 实现 `TokenCache`（`_token_pool: dict[str, TokenEntry]` + `asyncio.Lock`；100分钟 APScheduler 强制刷新；请求时 < 5 分钟到期触发补偿刷新）于 `mcp-platform/src/core/auth.py`
- [x] T020 实现指数退避重试装饰器（`api_retry_max` 次，初始 `api_retry_base_delay_ms` ms，适用于钉钉/飞书 API 调用）于 `mcp-platform/src/core/auth.py`
- [x] T021 实现 SIGTERM/SIGINT 优雅停机处理（FR-G010）：停止接受新请求、等待进行中请求（超时 `graceful_shutdown_timeout_sec` 后强制中止）、APScheduler 停止调度、SSE 推送 `server_shutdown` 事件、记录关机统计日志，于 `mcp-platform/src/main.py`

### 2C: 三大抽象接口（优先级方向 3）

- [x] T022 [P] 实现 `DocumentPort` ABC（方法：`doc_create`、`doc_edit_paragraph`、`doc_insert_table`、`doc_insert_image`、`doc_set_permission`、`doc_move`、`doc_export`、`doc_export_batch`，参数类型参照 `contracts/doc_tools.json`）于 `mcp-platform/src/ports/document_port.py`
- [x] T023 [P] 实现 `ReportPort` ABC（方法：`generate_report`、`get_report_task_status`，参数类型参照 `contracts/report_tools.json`）于 `mcp-platform/src/ports/report_port.py`
- [x] T024 [P] 实现 `RobotPort` ABC（方法：`send_message`、`send_broadcast`、`receive_event`、`query_history`，参数类型参照 `contracts/robot_tools.json`）于 `mcp-platform/src/ports/robot_port.py`
- [x] T025 [P] 实现三个 Mock 适配器（`MockDocAdapter`、`MockReportAdapter`、`MockRobotAdapter`）各自实现对应 Port 接口，返回固定测试数据，于 `mcp-platform/src/adapters/mock/`

### 2D: 数据库模型与存储层

- [x] T026 实现 SQLAlchemy async engine、SessionLocal factory 和 `get_db()` 依赖注入函数于 `mcp-platform/src/storage/database.py`
- [x] T027 [P] 实现 `AuditLog` ORM 模型（`log_id`/`timestamp`/`level`/`module`/`corp_id`/`app_key`/`trace_id`/`operation_type`/`target_id`/`result`/`payload` JSON）于 `mcp-platform/src/models/audit_log.py`
- [x] T028 [P] 实现 `ReportTask` ORM 模型（`task_id`/`template_id`/`data_source_config` JSON/`status` Enum pending/processing/completed/failed/`output_doc_id`/`created_at`/`completed_at`/`triggered_by`/`failure_reason`）于 `mcp-platform/src/models/report_task.py`
- [x] T029 [P] 实现 `ConversationSession` ORM 模型（`session_id`/`platform`/`current_turns`/`collected_params` JSON/`current_intent`/`fsm_state` Enum idle/collecting_params/confirming/executing/`started_at`/`last_active_at`）于 `mcp-platform/src/models/conversation.py`
- [x] T030 [P] 实现 `RobotMessage` ORM 模型（`message_id`/`session_id` FK/`group_id`/`sender_id`/`content`/`direction` Enum inbound/outbound/`matched_command`/`execution_result`/`timestamp`）于 `mcp-platform/src/models/conversation.py`
- [x] T031 生成 Alembic 初始迁移脚本（含全部 ORM 模型表结构），执行 `alembic revision --autogenerate -m "initial"` 并校验生成内容，于 `mcp-platform/migrations/versions/`
- [x] T032 [P] 实现 `AuditRepository`（异步 `append_log()`，按 `retention_days` 删除超期记录 `cleanup()`）于 `mcp-platform/src/storage/audit_repository.py`
- [x] T033 [P] 实现 `TaskRepository`（异步 `create_task()`/`update_status()`/`get_task()`/`reset_processing_to_failed()` 批量重置）于 `mcp-platform/src/storage/task_repository.py`
- [x] T034 [P] 实现 `ConversationRepository`（异步 `get_or_create_session()`/`update_fsm_state()`/`reset_executing_to_idle()` 批量重置/`cleanup()`）于 `mcp-platform/src/storage/conversation_repository.py`

### 2E: 日志与错误基础设施（优先级方向 9 基础部分）

- [x] T035 [P] 实现 structlog JSON 格式化日志配置，支持 `log_level` 动态设置，添加 FastAPI 请求 middleware 自动注入 `trace_id` 至日志上下文，于 `mcp-platform/src/core/logging.py`
- [x] T036 [P] 实现统一错误模型（`MCPError`、`PlatformError`、`AuthError`、`ResourceNotFoundError`、`PermissionDeniedError`）和 FastAPI 全局异常处理器（返回标准结构化 JSON 错误体），于 `mcp-platform/src/core/errors.py`
- [x] T037 [P] 实现 `trace_id` 请求上下文传播（`contextvars.ContextVar`，每次请求生成 UUID，注入响应头 `X-Trace-ID`），于 `mcp-platform/src/core/tracing.py`

**Checkpoint**: 配置加载、双平台 Token 刷新、三大接口定义、DB 迁移全部就绪，用户故事实现可并行启动

---

## Phase 3: User Story 1 — MCP文档操作全生命周期（双平台）(Priority: P1) 🎯 MVP

**目标**: 文档操作员可通过 MCP Tool（`doc_create`/`doc_edit_paragraph`/`doc_insert_table`/`doc_set_permission`/`doc_move`/`doc_export`/`doc_export_batch`）完整管控钉钉 + 飞书双平台文档

**独立验收标准**: 不依赖 Phase 4/5 即可验证文档操作全流程，可使用 Mock 适配器替代真实平台 SDK

### 3A: 钉钉文档适配器（优先级方向 4）

- [x] T038 [US1] 实现 `DingTalkDocAdapter.doc_create()`（调用 dingtalk-sdk 知识库创建文档 API，返回 `doc_id` + `url`，目录不存在时快速失败）于 `mcp-platform/src/adapters/dingtalk/doc_adapter.py`
- [x] T039 [US1] 实现 `DingTalkDocAdapter.doc_edit_paragraph()`（按段落索引替换/追加内容，支持富文本段落）于 `mcp-platform/src/adapters/dingtalk/doc_adapter.py`
- [x] T040 [US1] 实现 `DingTalkDocAdapter.doc_insert_table()` 和 `doc_insert_image()`（表格行列数据注入 + 图片 URL/Base64）于 `mcp-platform/src/adapters/dingtalk/doc_adapter.py`
- [x] T041 [US1] 实现 `DingTalkDocAdapter.doc_set_permission()`（按 userId/deptId 设置 read/edit/manage 分级权限）于 `mcp-platform/src/adapters/dingtalk/doc_adapter.py`
- [x] T042 [US1] 实现 `DingTalkDocAdapter.doc_move()`（移动文档到目标目录，目标目录不存在时快速失败返回结构化错误）于 `mcp-platform/src/adapters/dingtalk/doc_adapter.py`
- [x] T043 [US1] 实现 `DingTalkDocAdapter.doc_export()` 和 `doc_export_batch()`（单文档/批量导出 PDF/Word，文件超 `export_size_limit_mb` 时切换异步任务模式，返回 `task_id`）于 `mcp-platform/src/adapters/dingtalk/doc_adapter.py`
- [x] T044 [US1] 实现钉钉 Webhook 端点 `/webhook/dingtalk/events`（HMAC-SHA256 签名校验，失败返回 400；有效事件触发审计日志写入；相同 `event_id` 幂等处理不重复写入）于 `mcp-platform/src/adapters/dingtalk/webhook.py`
- [x] T045 [US1] 实现钉钉 Webhook 事件 → SSE 推送（有效文档变更事件通过 SSE 推送 `{event_id, doc_id, change_type, timestamp}` 至已订阅 MCP 客户端）于 `mcp-platform/src/adapters/dingtalk/webhook.py`

### 3B: 飞书文档适配器（优先级方向 5 文档部分）

- [x] T046 [P] [US1] 实现 `FeishuDocAdapter.doc_create()`（调用 lark-oapi 知识库创建 API，使用 `feishu_default_space_id`）于 `mcp-platform/src/adapters/feishu/doc_adapter.py`
- [x] T047 [P] [US1] 实现 `FeishuDocAdapter.doc_edit_paragraph()`、`doc_insert_table()`、`doc_insert_image()` 于 `mcp-platform/src/adapters/feishu/doc_adapter.py`
- [x] T048 [P] [US1] 实现 `FeishuDocAdapter.doc_set_permission()`、`doc_move()`、`doc_export()`、`doc_export_batch()` 于 `mcp-platform/src/adapters/feishu/doc_adapter.py`
- [x] T049 [P] [US1] 实现飞书 Open API 错误码统一映射（`99991663` → `resource_not_found`，`1254200` → `permission_denied` 等，禁止将平台原始错误码暴露给调用方）于 `mcp-platform/src/adapters/feishu/doc_adapter.py`
- [x] T050 [P] [US1] 实现飞书 Webhook 端点 `/webhook/feishu/events`（`verification_token` 签名校验；若配置 `feishu_encrypt_key` 则额外 AES-CBC 解密事件体；标准化为统一内部格式 `{event_id, doc_id, change_type, timestamp}`）于 `mcp-platform/src/adapters/feishu/webhook.py`

### 3C: 文档服务层与 MCP 工具注册（优先级方向 7 文档部分）

- [x] T051 [US1] 实现 `DocumentService`（按 `platform` 参数分发至 `DingTalkDocAdapter`/`FeishuDocAdapter`；统一 404/403/400 错误映射；所有写操作自动写入 `AuditLog`（FR-A007））于 `mcp-platform/src/services/document_service.py`
- [x] T052 [US1] 实现 `platform_router.py`（`platform` 参数必填验证：缺失返回 400 `{"error":"missing_required_field","field":"platform","allowed":["dingtalk","feishu"]}`；`platform` 不在已激活平台列表内返回 400 并列出当前激活平台），于 `mcp-platform/src/router/platform_router.py`
- [x] T053 [US1] 实现 `permission_checker.py`（admin/operator/reader 权限分级，API Key / Bearer Token 认证，凭证缺失或无效返回 401）于 `mcp-platform/src/router/permission_checker.py`
- [x] T054 [US1] 实现 `doc_create`、`doc_edit_paragraph`、`doc_insert_table` MCP Tool（按 `contracts/doc_tools.json` Input/Output Schema），于 `mcp-platform/src/tools/doc_tools.py`
- [x] T055 [US1] 实现 `doc_set_permission`、`doc_move`、`doc_export`、`doc_export_batch` MCP Tool（按 `contracts/doc_tools.json` Schema），于 `mcp-platform/src/tools/doc_tools.py`
- [x] T056 [US1] 实现 SSE 连接管理器（维护订阅客户端列表；超 `sse_max_connections` 时返回 HTTP 503 + `{"error":"sse_capacity_exceeded","limit":50}` + `Retry-After: 30`；优雅停机时推送 `server_shutdown` 事件），于 `mcp-platform/src/main.py`
- [x] T057 [US1] 注册全部 7 个文档 MCP Tool 至 MCP SDK，暴露 `/mcp/call` POST 端点和 `/mcp/events` SSE 端点，设置 `X-MCP-Version` 响应头（FR-G004），于 `mcp-platform/src/main.py`

**Checkpoint**: User Story 1 完全可验收——通过调用 `doc_create`→`doc_edit_paragraph`→`doc_set_permission`→`doc_export` 完整链路，审计日志可查，飞书+钉钉均可用

---

## Phase 4: User Story 2 — 一键触发标准化业务报告生成（双平台写入）(Priority: P2)

**目标**: 运营人员或调度器可通过 `report_generate` MCP Tool，指定数据源和模板，系统自动完成数据拉取→模板渲染→写入钉钉/飞书知识库

**独立验收标准**: 不依赖 Phase 5（机器人模块）即可独立验证报告生成全流程

### 4A: 数据源实现（优先级方向 6 数据部分）

- [x] T058 [P] [US2] 实现 `LocalFileSource`（支持 JSON/CSV 本地文件读取，路径安全校验防路径遍历）于 `mcp-platform/src/data_sources/local_file_source.py`
- [x] T059 [P] [US2] 实现 `HttpApiSource`（httpx 异步请求，支持 Basic Auth / Bearer Token 认证；不可达时快速失败返回结构化错误，禁止生成空白报告）于 `mcp-platform/src/data_sources/http_api_source.py`
- [x] T060 [P] [US2] 实现 `DingTalkFormSource`（通过 dingtalk-sdk 表单 API 按 `form_id` 拉取提交记录）于 `mcp-platform/src/data_sources/dingtalk_form_source.py`

### 4B: 报告模板引擎（优先级方向 6 模板部分）

- [x] T061 [US2] 实现 YAML 模板加载器，解析 `tpl_daily`/`tpl_project`/`tpl_stats` 三套固定分段结构和字段映射规则，于 `mcp-platform/src/services/report_service.py`
- [x] T062 [US2] 实现数据填充引擎（数据源数据 → 模板字段映射；空值以 `null_placeholder` 占位；禁止因空值抛出异常），于 `mcp-platform/src/services/report_service.py`
- [x] T063 [US2] 实现 `tpl_stats` 分页逻辑（数据行数超 `pagination_row_limit` 时自动分页写入多个文档段落，不截断数据），于 `mcp-platform/src/services/report_service.py`
- [x] T064 [US2] 实现报告元数据注入（生成时间、报告类型、数据截止时间戳、数据来源标识、触发方 `triggered_by`），于 `mcp-platform/src/services/report_service.py`

### 4C: 报告写入适配器

- [x] T065 [US2] 实现 `DingTalkReportAdapter.write_report()`（写入配置指定的 `archive_dir_path`，文档命名遵循模板规范如 `日报_YYYYMMDD_[触发方]`，全流程分阶段日志 FR-B009），于 `mcp-platform/src/adapters/dingtalk/report_adapter.py`
- [x] T066 [P] [US2] 实现 `FeishuReportAdapter.write_report()`（写入 `feishu_archive_dir_path`，飞书错误码统一映射，全流程分阶段日志 FR-B009）于 `mcp-platform/src/adapters/feishu/report_adapter.py`

### 4D: 异步任务管理与 MCP 工具注册

- [x] T067 [US2] 实现同步/异步转换逻辑（报告生成 > `report_async_timeout_sec` 时立即返回 `task_id`，后台继续执行；完成后通过机器人消息或回调 URL 通知调用方），于 `mcp-platform/src/services/report_service.py`
- [x] T068 [US2] 实现服务启动时 `ReportTask` 恢复扫描（将所有 `processing` 状态任务批量标记为 `failed`，`failure_reason: "service_restart"`，FR-C012），于 `mcp-platform/src/main.py`
- [x] T069 [P] [US2] 实现 `report_generate` MCP Tool（按 `contracts/report_tools.json` Schema，含 `platform`/`template_id`/`data_source_type`/`data_source_config`/`target_dir_path`/`report_title` 参数），于 `mcp-platform/src/tools/report_tools.py`
- [x] T070 [P] [US2] 实现 `report_task_status` MCP Tool（按 `task_id` 查询 `ReportTask` 状态，返回 status/progress/output_doc_id/failure_reason），于 `mcp-platform/src/tools/report_tools.py`
- [x] T071 [US2] 注册 2 个报告 MCP Tool 至 MCP SDK，于 `mcp-platform/src/main.py`

**Checkpoint**: User Story 2 完全可验收——`report_generate` 可从本地文件/HTTP接口/钉钉表单拉取数据，渲染三种模板，写入钉钉+飞书知识库，超时自动切换异步任务

---

## Phase 5: User Story 3 — 群成员@机器人执行文档操作和报告生成（双平台）(Priority: P3)

**目标**: 钉钉/飞书群成员可@机器人通过自然语言或标准指令触发文档创建、报告生成，机器人支持多轮对话（FSM），管理员/普通成员权限分级，内部/外部群话术隔离

**独立验收标准**: 可用沙箱模式（Mock 适配器）模拟群消息事件，验证指令识别、FSM 状态转移、权限校验，无需真实钉钉/飞书群环境

### 5A: 共享指令注册表与 FSM 状态机（优先级方向 8）

- [x] T072 [US3] 实现 `CommandRegistry`（从 `config/robot_commands.yaml` 加载指令规则，支持精确匹配和前缀匹配；文件变更时热加载无需重启，FR-C002），于 `mcp-platform/src/fsm/command_registry.py`
- [x] T073 [US3] 实现 `StateMachine`（FSM 4 状态：`idle`/`collecting_params`/`confirming`/`executing`；`session_id` 派生公式 `{platform}:{group_id}:{user_id}`；状态转移规则按 FR-C003 定义）于 `mcp-platform/src/fsm/state_machine.py`
- [x] T074 [US3] 实现 FSM 轮次上限处理（当轮消息正常处理后清除上下文，回复"对话轮次已达上限，本次会话已重置"，`max_conversation_turns` 可配置，FR-C003），于 `mcp-platform/src/fsm/state_machine.py`
- [x] T075 [US3] 实现 `confirming` 状态 `confirming_timeout_sec`（默认 180 秒，从 `GlobalSettings` 读取，FR-C003）无响应超时自动回退至 `idle`（回复"对话已超时"），于 `mcp-platform/src/fsm/state_machine.py`
- [x] T076 [P] [US3] 实现可选外部 LLM 兜底（`llm_fallback_enabled=true` 时转发至 `llm_api_url`，外部群渠道始终禁用，LLM 不可达时降级为"未识别指令"，FR-C011），于 `mcp-platform/src/fsm/llm_fallback.py`

### 5B: 机器人服务层

- [x] T077 [US3] 实现 `RobotService.handle_message()`（路由：精确指令匹配 → 前缀指令匹配 → FSM 参数收集 → 可选 LLM 兜底 → 回复"未识别指令"，任何情况不静默丢弃 FR-C008），于 `mcp-platform/src/services/robot_service.py`
- [x] T078 [US3] 实现管理员身份识别（(1) `admin_user_ids` 白名单 O(1) 查找；(2) 调用平台群成员角色 API（钉钉 `GET /v1.0/im/groups/{openConversationId}/members`，飞书 `GET /im/v1/chats/{chat_id}/members`）查询 owner/admin 角色；白名单为空时所有用户无管理员权限，FR-C005），于 `mcp-platform/src/services/robot_service.py`
- [x] T079 [US3] 实现内部/外部话术选择（按群聊属性或显式配置参数自动切换；外部话术严禁含内部文档 URL、员工姓名、部门信息 FR-C006/C007），于 `mcp-platform/src/services/robot_service.py`
- [x] T080 [US3] 实现全部对话记录持久化（每条消息写入 `RobotMessage`，关联 `ConversationSession`，保留 90 天 FR-C009），于 `mcp-platform/src/services/robot_service.py`
- [x] T081 [US3] 实现机器人消息推送 P95 ≤ 2 秒 SLO 监控（超时写入 `WARN` 日志，FR-C010），于 `mcp-platform/src/services/robot_service.py`

### 5C: 钉钉机器人适配器（优先级方向 4 机器人部分）

- [x] T082 [US3] 实现 `DingTalkRobotAdapter`（dingtalk-stream 长连接消息监听；@触发事件解析；卡片消息渲染发送），于 `mcp-platform/src/adapters/dingtalk/robot_adapter.py`
- [x] T083 [US3] 实现钉钉机器人指令到 `RobotService.handle_message()` 的调用桥接，于 `mcp-platform/src/adapters/dingtalk/robot_adapter.py`

### 5D: 飞书机器人适配器（优先级方向 5 机器人部分）

- [x] T084 [P] [US3] 实现 `FeishuRobotAdapter`（lark-oapi 事件订阅 `im.message.receive_v1`；飞书消息卡片渲染；`send_message()` / `send_broadcast()` 实现），于 `mcp-platform/src/adapters/feishu/robot_adapter.py`
- [x] T085 [P] [US3] 实现飞书机器人事件端点（`/webhook/feishu/events` 复用 Phase 3 的 webhook 处理，区分文档变更事件与机器人消息事件的路由），于 `mcp-platform/src/adapters/feishu/webhook.py`

### 5E: 机器人 MCP 工具注册（优先级方向 7 机器人部分）

- [x] T086 [P] [US3] 实现 `robot_send_message`、`robot_broadcast`、`robot_query_history` MCP Tool（按 `contracts/robot_tools.json` Schema），于 `mcp-platform/src/tools/robot_tools.py`
- [x] T087 [US3] 注册 3 个机器人 MCP Tool 至 MCP SDK，于 `mcp-platform/src/main.py`
- [x] T119 [US3] 对照类 Swagger 接口文档同步校验并调整三类 MCP Tool 代码定义，确保 `mcp-platform/src/router/mcp_router.py`、`mcp-platform/src/tools/doc_tools.py`、`mcp-platform/src/tools/report_tools.py`、`mcp-platform/src/tools/robot_tools.py` 中的工具名称、入参 schema、必填字段、默认值、错误返回与 `mcp-platform/docs/mcp-api.md` 和 `specs/001-mcp-core-modules/contracts/mcp-tools.swagger.json` 一致
- [x] T088 [US3] 实现服务启动时 `ConversationSession` FSM 恢复扫描（将 `executing` 状态重置为 `idle`，下次用户发消息时回复"服务已重启，请重新发送指令"；输出重置统计日志 FR-C012），于 `mcp-platform/src/main.py`

**Checkpoint**: User Story 3 完全可验收——群成员可@机器人执行 `/新建文档`/`/生成日报` 等指令，FSM 多轮对话保持上下文，管理员专属指令权限隔离，内外部话术正确切换

---

## Phase 6: Polish — 日志完善、测试、部署与文档（优先级方向 9 + 10 + 11 + 12）

**目标**: 生产就绪度提升——监控端点、数据清理、全面测试覆盖、部署守护、示例文档

### 6A: 生产运维能力（优先级方向 9 完善 + 11）

- [x] T089 实现 `/health`、`/health/dingtalk`、`/health/feishu`、`/ready` 健康检查端点（FR-G006 响应规范：status ok/degraded/down/disabled；`/ready` 校验所有已激活平台 Token 有效且 DB 连接正常），于 `mcp-platform/src/health/health_router.py`
- [x] T090 [P] 实现内置数据清理 APScheduler Job（`data_cleanup_enabled=true` 时按 `data_cleanup_cron` 触发，按 `audit_log_retention_days`/`conversation_retention_days` 删除超期记录，记录清理统计日志，FR-G011），于 `mcp-platform/src/main.py`
- [x] T091 [P] 实现 `POST /internal/cleanup` 端点（需 API Key 认证，请求体 `{"target":"audit_log"|"conversation"|"all"}`，外部触发数据清理，FR-G011），于 `mcp-platform/src/main.py`
- [x] T092 [P] 创建 `mcp-platform/deploy/mcp-platform.service` systemd 单元文件（工作目录、EnvironmentFile、RestartPolicy、非 root 用户运行）
- [x] T093 [P] 创建 `mcp-platform/deploy/supervisor.conf` supervisor 进程管理配置（作为 systemd 的替代方案）
- [x] T094 执行 `quickstart.md` 模式一（本地调试）完整验证流程：`poetry install` → `alembic upgrade head` → `uvicorn` 启动 → `/health` 返回 200，修复发现的问题，于 `mcp-platform/`

### 6B: 双平台单元与集成测试（优先级方向 10）

- [x] T095 [P] 编写钉钉鉴权单元测试（internal + ISV 两种模式，Token 刷新逻辑，expired Token 补偿刷新），于 `mcp-platform/tests/unit/test_dingtalk_auth.py`
- [x] T096 [P] 编写飞书鉴权单元测试（internal + ISV 两种模式），于 `mcp-platform/tests/unit/test_feishu_auth.py`
- [x] T097 [P] 编写 FSM 状态机单元测试（全部 4 状态的转移规则、轮次上限处理、180 秒超时），于 `mcp-platform/tests/unit/test_state_machine.py`
- [x] T098 [P] 编写 ReportService 单元测试（三种模板渲染、分页逻辑、空值占位符、数据源不可达快速失败），于 `mcp-platform/tests/unit/test_report_service.py`
- [x] T099 [P] 编写 MCP Tool Schema 契约测试（验证 `doc_tools.json`/`report_tools.json`/`robot_tools.json` 所有 Tool 的 inputSchema required 字段和 `platform` 校验），于 `mcp-platform/tests/contract/test_doc_tools.py`、`mcp-platform/tests/contract/test_report_robot_tools.py` 和 `mcp-platform/tests/contract/test_platform_routing.py`（验证 platform 参数必填与值域合规，FR-G008）
- [x] T100 [P] 编写钉钉文档操作集成测试（使用 `MockDocAdapter`，覆盖 `doc_create`→`doc_edit_paragraph`→`doc_set_permission`→`doc_export` 完整链路，审计日志写入验证），于 `mcp-platform/tests/integration/test_doc_integration.py`
- [x] T101 [P] 编写飞书文档操作集成测试（与 T100 对等，验证 FeishuDocAdapter 错误码映射），于 `mcp-platform/tests/integration/test_feishu_doc_integration.py`
- [x] T102 [P] 编写报告生成端到端集成测试（三种数据源、三种模板、同步/异步切换、分页逻辑；**含超时边界用例：mock 生成耗时 > `report_async_timeout_sec` 时断言必须立即返回 `task_id` 而非等待结果，SC-002**），于 `mcp-platform/tests/integration/test_report_integration.py`
- [x] T103 [P] 编写机器人对话集成测试（指令路由、FSM 多轮对话、管理员权限校验、内外话术隔离；**含外部话术内容合规断言：验证外部群渠道响应文本中不含内部文档 URL 前缀 `https://alidoc.aliyun.com/`、`dingtalk://` 协议链接及员工 ID 格式字符串，SC-007**），于 `mcp-platform/tests/integration/test_robot_integration.py`
- [ ] T104 执行 `pytest tests/` 全量测试，覆盖率目标 ≥ 80%，修复所有失败用例，于 `mcp-platform/`

### 6C: 示例脚本与使用文档（优先级方向 12）

- [x] T105 [P] 编写 `mcp-platform/examples/doc_operations.py`（演示 `doc_create`/`doc_edit_paragraph`/`doc_set_permission`/`doc_export` 完整调用序列，含 HTTP POST to `/mcp/call` 示例和响应解析）
- [x] T106 [P] 编写 `mcp-platform/examples/report_generation.py`（演示 `report_generate` 三种数据源和三种模板的调用示例，含异步任务轮询 `report_task_status`）
- [x] T107 [P] 编写 `mcp-platform/examples/robot_commands.py`（演示 `robot_send_message`/`robot_broadcast` MCP Tool 调用，以及机器人指令触发完整流程）
- [x] T108 [P] 编写完整 `mcp-platform/README.md`（安装、配置、三种部署模式快速启动、MCP Tool 索引、故障排查 FAQ）
- [x] T109 [P] 编写 `mcp-platform/docs/architecture.md`（6 层架构说明：tools→router→services→ports→adapters→storage；平台适配器模式说明；双活模型图示）
- [x] T120 [P] 完善整理全套结构化接口文档，补齐所有 MCP Tool 的接口名称、功能描述、请求参数、参数类型、必填标识、默认值、响应数据结构、状态码、错误码、请求示例、成功响应示例、失败响应示例、钉钉/飞书通用字段与平台特有字段，并统一排版为可直接对外交付文档，于 `mcp-platform/docs/mcp-api.md` 和 `specs/001-mcp-core-modules/contracts/mcp-tools.swagger.json`
- [x] T121 开发完成后编写并执行接口文档一致性契约校验，断言 `/mcp/tools/list` 暴露工具数量与 `mcp-platform/docs/mcp-api.md`、`specs/001-mcp-core-modules/contracts/mcp-tools.swagger.json` 完全一致，并校验 `/mcp/tools/call` 实际成功/失败返回结构与文档定义一致，于 `mcp-platform/tests/contract/test_mcp_api_docs_alignment.py`

---

## Dependencies & Execution Order

### Phase 依赖关系

- **Phase 1（Setup）**: 无依赖，立即可启动
- **Phase 2（Foundational）**: 依赖 Phase 1 完成 — **阻塞所有用户故事**
- **Phase 3（US1 文档）**: 依赖 Phase 2 完成，Phase 3 内部任务 3A/3B 可并行
- **Phase 4（US2 报告）**: 依赖 Phase 2 完成（依赖 DB 模型、Port 接口），与 Phase 3 可并行
- **Phase 5（US3 机器人）**: 依赖 Phase 2 完成，且**功能上依赖** Phase 3（报告指令调用文档写入），建议 Phase 3 完成后启动
- **Phase 6（Polish）**: 依赖全部用户故事阶段

### User Story 内部依赖

- **US1**: `3A 钉钉适配器` 和 `3B 飞书适配器` 可并行 → `3C 服务层+工具` 依赖适配器完成
- **US2**: `4A 数据源` 可并行 → `4B 模板引擎` 依赖 4A → `4C 报告写入` 依赖 4B → `4D 异步任务+工具` 依赖 4C
- **US3**: `5A FSM` 先行 → `5B 服务层` 依赖 5A → `5C 钉钉机器人` 和 `5D 飞书机器人` 可并行 → `5E 工具注册` 依赖 5C/5D

### 关键顺序约束

1. T013~T016（Config）→ T017~T021（Auth）→ T022~T025（接口抽象）→ T026~T034（DB）
2. T031（Alembic 迁移生成）必须在 T027~T030（ORM 模型）完成后执行
3. T051（DocumentService）依赖 T038~T050（适配器）全部完成
4. T077（RobotService）依赖 T072~T076（FSM）完成
5. T057（文档 Tool 注册）可与 T071（报告 Tool 注册）、T087（机器人 Tool 注册）合并在最终 main.py 中统一完成
6. T119（接口代码与类 Swagger 文档对齐）依赖 T057、T071、T087 完成；T121（实际返回与文档一致性校验）依赖 T119、T120 和全部接口开发任务完成

---

## Parallel Opportunities

### Phase 2 并行执行示例

```
T013 → T014 → T015 → T016  (Config, 串行)
              │
              ├─ T017 (钉钉 Auth)     ┐
              ├─ T018 (飞书 Auth)     ├─ T019 (TokenCache) → T020 (重试)
              │
              ├─ T022 (DocumentPort)  ┐
              ├─ T023 (ReportPort)    ├─ 完全并行
              ├─ T024 (RobotPort)     │
              └─ T025 (Mock 适配器)   ┘
              
              ├─ T026 (database.py)
              ├─ T027/T028/T029/T030  (ORM 模型，并行)
              └─ T031 (Alembic 迁移，依赖 T027-T030)
```

### Phase 3 并行执行示例（US1）

```
Phase 2 完成
├─ T038-T045 (钉钉文档适配器，串行按方法)      ┐
└─ T046-T050 (飞书文档适配器，并行标 [P])       ├─ T051 DocumentService → T052-T057
```

### Phase 4 与 Phase 3 可完全并行

```
Phase 2 完成 → Phase 3 和 Phase 4 同时启动（不同团队成员）
```

---

## Implementation Strategy

### MVP 范围（仅 Phase 1 + 2 + 3）

Phase 1 + 2 + 3 完成后即可交付 MVP：
- 双平台文档操作全部 7 个 MCP Tool 可用
- HMAC/AES 签名校验
- 审计日志 100% 覆盖
- 健康检查可用

### 增量交付顺序

1. **Milestone 1**: Phase 1 + 2 — 项目就绪，鉴权 + DB + 抽象接口 ✓
2. **Milestone 2**: Phase 3 — US1 文档操作 MVP ✓
3. **Milestone 3**: Phase 4 — US2 报告生成 ✓
4. **Milestone 4**: Phase 5 — US3 机器人对话 ✓
5. **Milestone 5**: Phase 6 — 全量测试 + 部署就绪 ✓

---

## Summary

| 阶段 | 任务数 | 对应优先级方向 | 可并行任务 |
|---|---|---|---|
| Phase 1: Setup | 12 (T001-T012) | 方向 1 | T003-T008, T010-T012 |
| Phase 2: Foundational | 25 (T013-T037) | 方向 2, 3, 9基础 | T022-T025, T027-T030, T035-T037 |
| Phase 3: US1 文档 | 20 (T038-T057) | 方向 4, 5文档, 7文档 | T046-T050 (飞书适配) |
| Phase 4: US2 报告 | 14 (T058-T071) | 方向 6, 7报告 | T058-T060, T065-T066, T069-T070 |
| Phase 5: US3 机器人 | 17 (T072-T088) | 方向 5机器人, 7机器人, 8 | T076, T084-T086 |
| Phase 6: Polish | 21 (T089-T109) | 方向 9完善, 10, 11, 12 | T090-T093, T095-T103, T105-T109 |
| Phase 6 补充（一致性修复）| 9 (T110-T118) | 完整性修复、性能测试、安全文档、导出任务追踪 | T111-T117 [P] |
| 接口文档专项补充 | 3 (T119-T121) | 类 Swagger 接口文档对齐、对外交付、实际返回校验 | T120 [P] |
| **合计** | **121 个任务** | 全部 12 个优先级方向 + 接口文档专项 | **56 个可并行任务** |

**建议 MVP 范围**: Phase 1 + 2 + 3（共 58 个任务，覆盖 US1 文档操作全平台功能）

---

## Phase 6 补充 — 一致性分析修复任务

> 来源：`/speckit.analyze` 两轮分析报告（一致性分析 + 风险分析）发现的补充任务。

### 6D: 补充修复任务

- [x] T110 [H1] 实现 `EnterpriseConfig` ORM 模型（字段：`corp_id`/`app_type`/`app_key`/`agent_id`/`default_space_id`/`archive_dir_path`/`scope`；ISV 模式额外含 `suite_key`；支持多企业配置数组读取）于 `mcp-platform/src/models/enterprise_config.py`；新增对应 Alembic 迁移脚本（逻辑上属于 Phase 2，应在 T031 迁移前执行，依赖 T027-T030）

- [x] T111 [P] [M4] 编写 `mcp-platform/tests/integration/test_sse_events.py`：覆盖 SSE 连接建立验证、`server_shutdown` 关闭事件推送验证、超过 `sse_max_connections` 时触发 HTTP 503 + `Retry-After` 响应头验证（依赖 T017）

- [x] T112 [P] [M4] 编写 `mcp-platform/tests/integration/test_webhook_hmac.py`：覆盖钉钉 HMAC-SHA256 有效签名→HTTP 200、无效签名→HTTP 400；飞书 `verification_token` 校验；相同 `event_id` 重放时幂等处理（不重复写入审计日志）（依赖 T020、T024）

- [x] T113 [P] [M4] 编写 `mcp-platform/tests/unit/test_platform_router.py`：覆盖三个断言——platform 参数缺失返回 HTTP 400、platform 值不在激活列表返回 HTTP 400 含激活列表说明、有效 platform 值正常分发至对应适配器（FR-G008）（依赖 T018）

- [x] T114 [P] [M5] 编写 `mcp-platform/tests/unit/test_document_service.py`：通过 Mock 适配器注入验证——审计日志在每次文档操作后自动写入（`AuditRepository` 被调用）、404/403 错误正确映射为结构化错误响应、`platform` 参数分发至对应正确适配器实例（依赖 T032-T034）

- [x] T115 [M3] 编写性能基准测试套件：`mcp-platform/tests/performance/test_doc_write_perf.py`（使用 `httpx` 并发 10 请求，断言 `doc_create` P95 响应时间 ≤ 5s，SC-001）；`mcp-platform/tests/performance/test_robot_push_perf.py`（机器人消息推送 P95 ≤ 2s，SC-003）；测试失败时输出实测 P95 值便于诊断（依赖 T089-T094 部署就绪环境）

- [x] T116 [P] [C1] 创建 `mcp-platform/config/archive.yml`（定义 `dingtalk_archive_dir` 和 `feishu_archive_dir` 默认归档路径，从 `config/config.yaml` 中分离归档相关配置键，遵循宪法 Principle VI MUST 独立文件配置）；在 `mcp-platform/src/core/config.py` 中新增 `load_archive_config()` 函数解析此文件并合并至 `AppConfig`（依赖 T015，建议在 T016 之前完成）

- [x] T117 [P] [R2-1] 创建 `mcp-platform/docs/permissions.md`，包含：① 钉钉应用最小权限清单（`Drive.Write.AllDoc`/`Drive.Read.AllDoc`/`Wiki.Node.Write`/`Chat.Bot.Send`/`Contact.Group.Read` 及 ISV 套件额外权限）；② 飞书应用最小权限清单（`docx:document`/`wiki:node`/`im:message`/`im:chat.member:readonly` 等）；③ 企业后台权限申请步骤；④ 权限被吊销或缺失时的服务降级行为说明（依赖 T014）

- [x] T118 [N5] 在 `ReportTask` ORM 模型中新增 `task_type` 字段（Enum：`report` / `doc_export`，默认 `report`），并生成对应 Alembic 迁移脚本；更新 `TaskRepository.create_task()` 接受 `task_type` 参数；在 `doc_export_batch` 实现中（T043）落库异步导出任务至 `ReportTask`（`task_type=doc_export`）；实现 `doc_export_task_status` MCP Tool（复用 `TaskRepository.get_task()`，按 `task_id` 返回 status/progress/output_url/failure_reason），注册至 MCP SDK，于 `mcp-platform/src/tools/doc_tools.py` 和 `mcp-platform/src/models/report_task.py`（FR-A009）

