# Implementation Plan: 多平台MCP中控服务（钉钉 + 飞书）

**Branch**: `001-mcp-core-modules` | **Date**: 2026-05-19 | **Spec**: [spec.md](spec.md)  
**Input**: Feature specification from `/specs/001-mcp-core-modules/spec.md`

## Summary

构建一个以 **HTTP + SSE** 为传输层的 MCP 中控服务，统一接入钉钉和飞书两大企业协作平台，提供文档操作、智能报告生成、机器人对话三大能力域。  

核心架构决策：**抽象接口 + 平台适配器**（`DocumentPort` / `ReportPort` / `RobotPort`），MCP Tool 路由层按 `platform` 参数分发至 `DingTalkDocAdapter` 或 `FeishuDocAdapter`，业务层对平台完全透明。单实例双活运行，支持通过配置自动退化为单平台模式。配置驱动多租户，两平台各自支持 `internal` 和 `isv` 两种应用类型。

技术栈：Python 3.11+ / FastAPI / mcp-python-sdk / `dingtalk-sdk` + `lark-oapi` / SQLite（本地）+ PostgreSQL（生产）。

## Technical Context

**Language/Version**: Python 3.11+（asyncio 原生 async/await，充分利用 FastAPI + asyncio SSE）  
**Primary Dependencies**:
- `fastapi` + `uvicorn[standard]`：HTTP 服务器 + SSE 推送
- `mcp`（Model Context Protocol Python SDK）：标准 MCP 协议实现
- `dingtalk-sdk`（官方）+ `dingtalk-stream`：钉钉开放平台 SDK + 事件流
- `lark-oapi`（飞书官方 Python SDK）：飞书开放平台全 API 覆盖
- `pydantic` v2：配置验证、输入校验、Tool Schema 生成
- `sqlalchemy` + `alembic`：ORM + 数据库迁移（审计日志 / 对话记录）
- `pyyaml` / `python-dotenv`：配置文件解析 + .env 支持
- `apscheduler`（后台 Token 刷新调度）
- `httpx`：异步 HTTP 客户端（外部数据源接入 / LLM API 转发）
- `structlog`：结构化 JSON 日志

**Storage**:
- 审计日志（AuditLog）：SQLite（本地开发）/ PostgreSQL（生产），追加写入，不可修改
- 对话记录（ConversationSession + RobotMessage）：SQLite / PostgreSQL，90 天保留
- 报告任务状态（ReportTask）：同上
- 会话上下文缓存：运行时 FSM 状态存于服务内存（加速多轮对话读写）+ `ConversationSession` 数据库同步持久化（支持服务重启后 `executing` 会话扫描与批量重置，FR-C012）
- 配置文件：YAML（`config/config.yaml`）+ 环境变量覆盖

**Testing**: `pytest` + `pytest-asyncio` + `httpx` 异步测试客户端；Mock 适配器替换真实 SDK 层做单元测试；`pytest-cov` 覆盖率报告  
**Target Platform**: Linux Server（Ubuntu 22.04+）/ Docker；本地开发支持 macOS / Windows  
**Project Type**: Web Service（HTTP API Server + SSE Event Stream）  

**Performance Goals**:
- 文档写操作 P95 ≤ 5s（含 SDK API 调用）
- 机器人消息推送 P95 ≤ 2s
- 报告生成同步路径 P95 ≤ 60s，超时 100% 转异步任务

**Constraints**:
- `platform` 参数所有 Tool 均必填，缺失返回 HTTP 400
- AppKey / AppSecret 严禁出现在代码仓库，MUST 通过环境变量注入
- 外部群渠道 LLM 兜底 MUST 强制禁用（防话术泄露）
- Token 刷新 MUST 在过期前自动续期，不得依赖请求触发

**Scale/Scope**: 单实例服务，支持多企业多账号配置数组；预计并发 MCP Tool 调用 ≤ 100 QPS；SSE 并发订阅 ≤ 50 客户端

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

依据《钉钉MCP中控服务 Constitution v1.0.0》逐项核查：

- [x] **原则 I — MCP 协议标准化**：所有 MCP Tool 定义均通过 `pydantic` v2 模型生成 JSON Schema（inputSchema / outputSchema），`platform` 字段在全部 Tool 标记为 required；缺失或格式错误时返回标准 MCP 错误响应，不静默降级；`X-MCP-Version` 响应头声明协议版本。**通过**。
- [x] **原则 II — 平台官方 SDK 优先**：钉钉使用官方 `dingtalk-sdk` + `dingtalk-stream`；飞书使用官方 `lark-oapi`；两者均在 `pyproject.toml` 中显式锁定版本；禁止使用任何非官方第三方 wrapper 访问平台核心 API。**通过**。
- [x] **原则 III — 能力边界清晰分层**：三大能力域（doc / report / robot）通过抽象接口（Port）物理隔离；MCP Tool 命名空间：`doc_*` / `report_*` / `robot_*`；跨域调用 MUST 通过 Service 层接口，禁止直接引用其他域实现类。**通过**。
- [x] **原则 IV — 可观测性与操作留痕**：所有文档写操作、报告生成、机器人对话 MUST 写入 AuditLog（追加写入，不可修改）；`trace_id` 由请求入口生成并贯穿全链路；日志格式为结构化 JSON（`structlog`），审计日志与运行日志分开存储。**通过**。
- [x] **原则 V — 配置驱动多租户隔离**：AppKey / AppSecret / App Secret 全部通过环境变量注入，禁止硬编码；多企业支持配置数组；权限分级（admin/operator/reader）在 MCP Tool 路由层强制校验；越权返回 403。**通过**。
- [x] **原则 VI — 文档统一归档规范**：归档路径统一在 `config/archive.yml` 中声明（`dingtalk_archive_dir` / `feishu_archive_dir`），由 `load_archive_config()` 合并至 `AppConfig`（T116）；所有生成文档通过 `archive_dir_path` / `feishu_archive_dir_path` 运行时路径归档；报告文档含完整元数据（生成时间、数据来源、触发方）；禁止在配置路径外创建游离文档。**通过**。
- [x] **原则 VII — 机器人话术分层管控**：内部/外部话术两套独立配置；外部群渠道 MUST 强制禁用 LLM 兜底；话术模板可热加载；误触外部话术路由时记录 WARN 日志。**通过**。

**Constitution Gate**: ✅ 7/7 通过，无违规项，可进入 Phase 0。

## Project Structure

### Documentation (this feature)

```text
specs/001-mcp-core-modules/
├── plan.md              # This file
├── research.md          # Phase 0 output — SDK 对比、存储选型、错误码映射
├── data-model.md        # Phase 1 output — 实体关系、字段定义、状态机
├── quickstart.md        # Phase 1 output — 本地开发启动指南
├── contracts/           # Phase 1 output — MCP Tool JSON Schema 定义
│   ├── doc_tools.json
│   ├── report_tools.json
│   └── robot_tools.json
└── tasks.md             # Phase 2 output（由 /speckit.tasks 生成）
```

### Source Code (repository root)

```text
mcp-platform/                          # 项目根目录
├── pyproject.toml                     # 依赖声明与版本锁定（Poetry）
├── .env.example                       # 环境变量模板（禁止提交真实密钥）
├── Dockerfile
├── docker-compose.yml                 # 本地全栈启动（含 PostgreSQL）
├── README.md
│
├── config/
│   ├── config.yaml                    # 多企业配置（钉钉 + 飞书，数组格式）
│   ├── archive.yml                    # 文档归档路径统一配置（宪法 Principle VI MUST）
│   ├── robot_commands.yaml            # 共享指令注册表（两平台共用）
│   ├── templates/                     # 报告模板定义
│   │   ├── tpl_daily.yaml
│   │   ├── tpl_project.yaml
│   │   └── tpl_stats.yaml
│   └── speech/                        # 话术配置（热加载）
│       ├── internal.yaml
│       └── external.yaml
│
├── src/
│   ├── main.py                        # FastAPI 应用入口 + MCP 服务注册
│   │
│   ├── core/                          # 框架核心（无业务逻辑）
│   │   ├── config.py                  # Pydantic 配置模型（ConfigLoader）
│   │   ├── logging.py                 # structlog 初始化 + trace_id 注入
│   │   ├── auth.py                    # 平台 SDK TokenCache 管理 + 指数退避重试（MCP API Key 校验见 router/permission_checker.py）
│   │   ├── errors.py                  # 统一错误响应模型（MCP + HTTP 错误码映射）
│   │   └── tracing.py                 # trace_id 上下文管理
│   │
│   ├── ports/                         # 平台无关抽象接口层（Port 接口定义）
│   │   ├── document_port.py           # DocumentPort（ABC）
│   │   ├── report_port.py             # ReportPort（ABC）
│   │   └── robot_port.py              # RobotPort（ABC）
│   │
│   ├── adapters/                      # 平台适配器实现层
│   │   ├── dingtalk/
│   │   │   ├── auth.py                # internal / isv 两种鉴权 + Token 刷新
│   │   │   ├── doc_adapter.py         # DingTalkDocAdapter(DocumentPort)
│   │   │   ├── report_adapter.py      # DingTalkReportAdapter(ReportPort)
│   │   │   ├── robot_adapter.py       # DingTalkRobotAdapter(RobotPort)
│   │   │   └── webhook.py             # /webhook/dingtalk/events（HMAC 校验 + 幂等）
│   │   ├── feishu/
│   │   │   ├── auth.py                # internal / isv 鉴权 + Token 刷新（飞书）
│   │   │   ├── doc_adapter.py         # FeishuDocAdapter(DocumentPort)
│   │   │   ├── report_adapter.py      # FeishuReportAdapter(ReportPort)
│   │   │   ├── robot_adapter.py       # FeishuRobotAdapter(RobotPort)
│   │   │   └── webhook.py             # /webhook/feishu/events（Verification Token + 加密）
│   │   └── mock/
│   │       ├── mock_doc_adapter.py    # MockDocAdapter（单元测试 / 沙箱模式）
│   │       ├── mock_report_adapter.py
│   │       └── mock_robot_adapter.py
│   │
│   ├── router/                        # MCP Tool 路由层
│   │   ├── platform_router.py         # platform 参数校验 + 适配器分发
│   │   └── permission_checker.py      # admin / operator / reader 权限校验
│   │
│   ├── services/                      # 通用业务逻辑层（调用 Port 接口）
│   │   ├── document_service.py        # 文档 CRUD、批量导出、权限管理
│   │   ├── report_service.py          # 数据拉取、模板渲染、异步任务管理
│   │   └── robot_service.py           # FSM 状态机、指令路由、话术选择
│   │
│   ├── tools/                         # MCP Tool 定义层（Tool Schema + 入参校验）
│   │   ├── doc_tools.py               # doc_create / doc_edit / doc_export 等
│   │   ├── report_tools.py            # report_generate / report_status
│   │   └── robot_tools.py             # robot_send / robot_session_reset
│   │
│   ├── models/                        # SQLAlchemy ORM 模型
│   │   ├── audit_log.py               # AuditLog（追加写入）
│   │   ├── report_task.py             # ReportTask（异步任务状态）
│   │   ├── conversation.py            # ConversationSession + RobotMessage
│   │   └── enterprise_config.py       # EnterpriseConfig（运行时缓存）
│   │
│   ├── fsm/                           # 机器人 FSM 状态机
│   │   ├── command_registry.py        # 共享指令注册表（两平台共用）
│   │   ├── state_machine.py           # 参数收集 FSM（多轮对话上下文）
│   │   └── llm_fallback.py            # 可选 LLM 兜底（外部群强制禁用）
│   │
│   ├── data_sources/                  # 报告数据源接入层
│   │   ├── local_file_source.py       # JSON / CSV 本地文件
│   │   ├── http_api_source.py         # 外部 HTTP 接口（含鉴权）
│   │   └── dingtalk_form_source.py    # 钉钉表单数据拉取
│   │
│   ├── storage/                       # 存储抽象层
│   │   ├── database.py                # SQLAlchemy engine + session 管理
│   │   ├── audit_repository.py        # AuditLog 写入（追加模式）
│   │   ├── task_repository.py         # ReportTask CRUD
│   │   └── conversation_repository.py # ConversationSession / RobotMessage
│   │
│   └── health/                        # 健康检查
│       └── health_router.py           # /health /health/dingtalk /health/feishu /ready
│
├── migrations/                        # Alembic 数据库迁移脚本
│
└── tests/
    ├── unit/
    │   ├── test_document_service.py   # Mock 适配器注入，纯业务逻辑测试
    │   ├── test_report_service.py
    │   ├── test_robot_fsm.py          # FSM 状态机单元测试
    │   └── test_platform_router.py    # platform 参数校验测试
    ├── integration/
    │   ├── test_doc_tools_api.py      # HTTP 客户端集成测试（TestClient）
    │   ├── test_sse_events.py         # SSE 推送集成测试
    │   └── test_webhook_hmac.py       # HMAC 签名校验集成测试
    └── contract/
        ├── test_mcp_schema.py         # MCP Tool Schema 合规性验证
        └── test_platform_routing.py   # platform 参数必填校验合规测试
```

**Structure Decision**: 单项目，分层六层（tools → router → services → ports → adapters → storage）。Port 接口层物理隔离平台实现，业务层 services 只依赖 Port 接口和 storage，不导入任何 adapter 具体实现类。

## Complexity Tracking

无宪法违规项，无需记录。
