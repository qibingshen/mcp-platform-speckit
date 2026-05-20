# Tasks: 双平台办公 MCP 服务、Swagger 在线文档与 CLI 命令行工具

**Input**: Design documents from `/specs/003-cli-mcp-tools/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: 本功能规格明确要求整体单元测试、双平台联调、CLI 全命令自测和场景联调，因此包含 unit、contract、integration、performance 和文档验证任务。

**Organization**: 任务按用户故事和用户指定开发顺序组织：基础工程与双平台授权 → 钉钉/飞书文档、报告、机器人业务逻辑 → MCP 统一入口 → Swagger 文档服务 → CLI 独立工具 → 整体验证与部署文档。CLI 任务为追加阶段，不改变原有业务和 Swagger 开发顺序与优先级。

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 完成基础工程搭建、通用配置、依赖声明和测试骨架，为原有业务、Swagger 与新增 CLI 提供共同基础。

- [X] T001 更新 Python 包元数据和命令入口占位配置，确认 CLI 使用标准库 `argparse` 且不新增运行时解析依赖，在 `mcp-platform/pyproject.toml`
- [X] T002 [P] 确认测试目录分层并补齐 CLI 测试包初始化文件，在 `mcp-platform/tests/unit/__init__.py`、`mcp-platform/tests/contract/__init__.py`、`mcp-platform/tests/integration/__init__.py`
- [X] T003 [P] 新增 CLI 源码包目录初始化文件，在 `mcp-platform/src/cli/__init__.py` 和 `mcp-platform/src/cli/commands/__init__.py`
- [X] T004 [P] 新增 CLI 测试夹具基础文件，提供临时配置文件、Mock 服务地址和命令执行 helper，在 `mcp-platform/tests/conftest.py`
- [X] T005 [P] 新增 CLI 契约测试样例数据目录和示例 payload，在 `mcp-platform/tests/fixtures/cli/command_payloads.json` 和 `mcp-platform/tests/fixtures/cli/result_payloads.json`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 完成通用配置、双平台授权封装、错误模型、日志追踪和服务容器基础能力；本阶段完成前不得开始用户故事实现。

**CRITICAL**: No user story work can begin until this phase is complete.

- [X] T006 [P] 完善全局配置模型以覆盖 Swagger、双平台密钥引用、归档路径和 CLI 可读取配置来源，在 `mcp-platform/src/core/config.py`
- [X] T007 [P] 完善统一错误码和异常转换，覆盖参数错误、权限不足、服务不可用、平台失败和内部错误，在 `mcp-platform/src/core/errors.py`
- [X] T008 [P] 完善 trace 生成、透传和日志关联工具，在 `mcp-platform/src/core/tracing.py`
- [X] T009 [P] 完善结构化日志初始化和敏感字段脱敏规则，在 `mcp-platform/src/core/logging.py`
- [X] T010 [P] 完善通用鉴权 Header 校验和调用方上下文提取，在 `mcp-platform/src/core/auth.py`
- [X] T011 [P] 完善钉钉授权封装和 token 刷新错误映射，在 `mcp-platform/src/adapters/dingtalk/auth.py`
- [X] T012 [P] 完善飞书授权封装和 token 刷新错误映射，在 `mcp-platform/src/adapters/feishu/auth.py`
- [X] T013 完善平台路由和权限检查对双平台、企业标识、能力域和操作类型的统一判断，在 `mcp-platform/src/router/platform_router.py` 和 `mcp-platform/src/router/permission_checker.py`
- [X] T014 完善服务容器装配，使文档、报告、机器人、平台 adapter、存储和配置在同一入口复用，在 `mcp-platform/src/container.py`
- [X] T015 [P] 编写通用配置、授权、错误、trace 和权限基础单元测试，在 `mcp-platform/tests/unit/test_config.py`、`mcp-platform/tests/unit/test_dingtalk_auth.py`、`mcp-platform/tests/unit/test_feishu_auth.py`、`mcp-platform/tests/unit/test_platform_router.py`

**Checkpoint**: 基础配置、授权、日志、错误、权限和容器装配就绪后，业务用户故事可以开始。

---

## Phase 3: User Story 1 - 通过统一 MCP 调用双平台办公能力：核心业务逻辑 (Priority: P1) MVP

**Goal**: 保留并完成钉钉、飞书文档、报告、机器人核心业务逻辑，确保上层业务语义、返回结构、错误结构和审计行为一致。

**Independent Test**: 在 Mock/沙箱平台中调用文档、报告、机器人服务层能力，验证成功响应、失败响应、审计日志和双平台隔离一致。

### Tests for User Story 1

- [X] T016 [P] [US1] 编写文档全生命周期服务单元测试，覆盖创建、写入、插入表格、权限、移动、导出和导出状态，在 `mcp-platform/tests/unit/test_document_service.py`
- [X] T017 [P] [US1] 编写报告生成服务单元测试，覆盖数据完整性校验、模板渲染、任务创建和失败原因，在 `mcp-platform/tests/unit/test_report_service.py`
- [X] T018 [P] [US1] 编写机器人指令与闲聊分流单元测试，覆盖混合意图优先功能指令，在 `mcp-platform/tests/unit/test_command_parser.py` 和 `mcp-platform/tests/unit/test_state_machine.py`
- [X] T019 [P] [US1] 编写双平台文档集成测试，覆盖钉钉、飞书和 Mock adapter 的统一返回语义，在 `mcp-platform/tests/integration/test_doc_lifecycle.py` 和 `mcp-platform/tests/integration/test_feishu_doc_integration.py`
- [X] T020 [P] [US1] 编写报告与机器人集成测试，覆盖任务状态、消息推送、广播和历史查询，在 `mcp-platform/tests/integration/test_report_integration.py` 和 `mcp-platform/tests/integration/test_robot_integration.py`

### Implementation for User Story 1

- [X] T021 [P] [US1] 完善文档端口模型和文档业务 DTO，在 `mcp-platform/src/ports/document_port.py` 和 `mcp-platform/src/ports/models.py`
- [X] T022 [P] [US1] 完善报告端口模型和报告任务 DTO，在 `mcp-platform/src/ports/report_port.py` 和 `mcp-platform/src/models/report_task.py`
- [X] T023 [P] [US1] 完善机器人端口模型和会话 DTO，在 `mcp-platform/src/ports/robot_port.py` 和 `mcp-platform/src/models/conversation.py`
- [X] T024 [US1] 完善钉钉文档、报告和机器人 adapter 的统一错误映射与字段转换，在 `mcp-platform/src/adapters/dingtalk/document.py`、`mcp-platform/src/adapters/dingtalk/report.py`、`mcp-platform/src/adapters/dingtalk/robot.py`
- [X] T025 [US1] 完善飞书文档、报告和机器人 adapter 的统一错误映射与字段转换，在 `mcp-platform/src/adapters/feishu/document.py`、`mcp-platform/src/adapters/feishu/report.py`、`mcp-platform/src/adapters/feishu/robot.py`
- [X] T026 [US1] 完善 Mock adapter 的文档、报告和机器人能力，支持无真实凭证的基础验收，在 `mcp-platform/src/adapters/mock/document.py`、`mcp-platform/src/adapters/mock/report.py`、`mcp-platform/src/adapters/mock/robot.py`
- [X] T027 [US1] 实现文档服务统一业务编排和审计记录，在 `mcp-platform/src/services/document_service.py` 和 `mcp-platform/src/storage/audit_repository.py`
- [X] T028 [US1] 实现报告服务模板渲染、数据源读取、任务状态和归档写入，在 `mcp-platform/src/services/report_service.py`、`mcp-platform/src/services/template_engine.py`、`mcp-platform/src/storage/task_repository.py`
- [X] T029 [US1] 实现机器人服务消息发送、广播、历史查询和上下文维护，在 `mcp-platform/src/services/robot_service.py`、`mcp-platform/src/storage/conversation_repository.py`
- [X] T030 [US1] 完善 webhook 入口对钉钉和飞书事件的签名校验、平台路由和功能指令分流，在 `mcp-platform/src/router/webhook_router.py`、`mcp-platform/src/adapters/dingtalk/webhook.py`、`mcp-platform/src/adapters/feishu/webhook.py`

**Checkpoint**: User Story 1 核心业务逻辑可通过服务层和集成测试独立验收。

---

## Phase 4: User Story 1 - MCP 统一服务入口封装 (Priority: P1)

**Goal**: 保留统一 MCP 协议入口，确保所有业务能力可通过 MCP Tool 发现和调用，并共享权限、错误、日志、审计和 trace 语义。

**Independent Test**: 调用 `POST /mcp/tools/list` 和 `POST /mcp/tools/call`，验证 12 个业务 Tool 的 schema、成功结果、错误语义和审计记录。

### Tests for MCP Entry

- [X] T031 [P] [US1] 编写文档 MCP Tool 契约测试，覆盖 `document.*` Tool 的 `name`、`description`、`inputSchema` 和错误结构，在 `mcp-platform/tests/contract/test_doc_tools.py`
- [X] T032 [P] [US1] 编写报告和机器人 MCP Tool 契约测试，覆盖 `report.*` 和 `robot.*` Tool 的发现与调用，在 `mcp-platform/tests/contract/test_report_robot_tools.py`
- [X] T033 [P] [US1] 编写 MCP API 与业务服务集成测试，覆盖工具列表、工具调用、未知工具、缺参和权限失败，在 `mcp-platform/tests/integration/test_doc_integration.py` 和 `mcp-platform/tests/integration/test_sse_events.py`

### Implementation for MCP Entry

- [X] T034 [US1] 完善文档 Tool 函数与入参 schema 映射，在 `mcp-platform/src/tools/doc_tools.py`
- [X] T035 [US1] 完善报告 Tool 函数与任务状态 schema 映射，在 `mcp-platform/src/tools/report_tools.py`
- [X] T036 [US1] 完善机器人 Tool 函数与消息历史 schema 映射，在 `mcp-platform/src/tools/robot_tools.py`
- [X] T037 [US1] 完善 MCP Tool 注册表、调用分发、统一错误响应和 SSE 事件广播，在 `mcp-platform/src/router/mcp_router.py`
- [X] T038 [US1] 完善 FastAPI 应用入口，注册 health、internal、mcp、webhook 路由和生命周期资源，在 `mcp-platform/src/main.py`

**Checkpoint**: User Story 1 的 MCP 主入口完整可用，原有业务开发任务优先级不变。

---

## Phase 5: User Story 2 - Swagger 在线文档服务 (Priority: P2)

**Goal**: 保留并完成 Swagger 依赖集成、接口注解、OpenAPI 生成、网页文档服务和 Try it out 代理，且不改变 MCP 主链路。

**Independent Test**: 开启 Swagger 文档服务后访问 `/swagger`、`/docs`、`/openapi.json`，验证 100% MCP Tool 展示、Try it out 代理、端口配置和生产禁用策略。

### Tests for User Story 2

- [X] T039 [P] [US2] 编写 Swagger 配置单元测试，覆盖开关、端口、访问路径、Try it out 和生产策略，在 `mcp-platform/tests/unit/test_swagger_docs_config.py`
- [X] T040 [P] [US2] 编写 OpenAPI 生成单元测试，验证所有 MCP Tool 的参数、响应、错误码和示例同步，在 `mcp-platform/tests/unit/test_openapi_builder.py`
- [X] T041 [P] [US2] 编写 Swagger 契约和 MCP 对齐测试，覆盖 OpenAPI 与 `TOOLS` 的一致性，在 `mcp-platform/tests/contract/test_swagger_docs_contract.py` 和 `mcp-platform/tests/contract/test_mcp_api_docs_alignment.py`
- [X] T042 [P] [US2] 编写 Swagger 文档服务集成测试，覆盖 `/swagger`、`/docs`、`/openapi.json`、Try it out 和端口冲突降级，在 `mcp-platform/tests/integration/test_swagger_docs_service.py`

### Implementation for User Story 2

- [X] T043 [US2] 完善 Swagger 元数据、标签、错误码和示例生成规则，在 `mcp-platform/src/docs/metadata.py`
- [X] T044 [US2] 完善 OpenAPI builder 从 `mcp-platform/src/router/mcp_router.py` 的 `TOOLS` 生成文档，在 `mcp-platform/src/docs/openapi_builder.py`
- [X] T045 [US2] 实现 Swagger UI 和多路径访问页面，在 `mcp-platform/src/docs/ui.py` 和 `mcp-platform/src/docs/app.py`
- [X] T046 [US2] 实现 Try it out 到 `/mcp/tools/call` 的代理，并继承鉴权、权限、审计和 trace，在 `mcp-platform/src/docs/proxy.py`
- [X] T047 [US2] 完善主服务生命周期中的 Swagger 附属服务启动、关闭、端口占用降级和生产禁用策略，在 `mcp-platform/src/main.py`

**Checkpoint**: User Story 2 可独立通过浏览器和契约测试验收，Swagger 阶段完成后再进入新增 CLI 阶段。

---

## Phase 6: User Story 3 - 新增 CLI 命令行工具 (Priority: P3)

**Goal**: 新增 CLI 工具，支持服务运维、平台配置、业务调用、Swagger 管理、日志诊断、权限自检、连通性检测、本地调用和全局调用；CLI 必须复用 MCP/服务能力，不新增独立业务路径。

**Independent Test**: 在本地模块调用和全局安装调用两种方式下执行帮助、配置、服务状态、Swagger 开关、文档创建、报告生成、机器人推送、日志查询、权限自检和连通性检测命令，验证与 MCP/Swagger 等价调用一致。

### Tests for User Story 3

- [X] T048 [P] [US3] 编写 CLI parser 单元测试，覆盖顶层帮助、命令分组、参数缺失、参数错误和退出码，在 `mcp-platform/tests/unit/test_cli_parser.py`
- [X] T049 [P] [US3] 编写 CLI 参数校验单元测试，覆盖平台枚举、端口范围、路径可写性、敏感字段脱敏和冲突参数，在 `mcp-platform/tests/unit/test_cli_validators.py`
- [X] T050 [P] [US3] 编写 CLI 输出格式单元测试，覆盖 human、json、quiet、错误提示、next_steps 和 exit_code，在 `mcp-platform/tests/unit/test_cli_output.py`
- [X] T051 [P] [US3] 编写 CLI 命令契约测试，验证命令定义符合 `specs/003-cli-mcp-tools/contracts/cli-command-contract.json`，在 `mcp-platform/tests/contract/test_cli_command_contract.py`
- [X] T052 [P] [US3] 编写 CLI 与 MCP 对齐契约测试，验证业务命令全部映射 `TOOLS` 且无 CLI 专属业务路径，在 `mcp-platform/tests/contract/test_cli_mcp_alignment.py`
- [X] T053 [P] [US3] 编写 CLI 服务运维集成测试，覆盖 `service status/start/stop/restart/health/ready`，在 `mcp-platform/tests/integration/test_cli_service_commands.py`
- [X] T054 [P] [US3] 编写 CLI 配置集成测试，覆盖交互式配置、直接参数配置、配置校验、凭证状态和敏感值保护，在 `mcp-platform/tests/integration/test_cli_config_commands.py`
- [X] T055 [P] [US3] 编写 CLI 业务命令集成测试，覆盖 `document create/edit/export-status`、`report generate/status`、`robot send/broadcast/history`，在 `mcp-platform/tests/integration/test_cli_business_commands.py`
- [X] T056 [P] [US3] 编写 CLI Swagger 管理和诊断集成测试，覆盖 `docs enable/disable/port/path/status/openapi`、日志查询、权限自检和连通性检测，在 `mcp-platform/tests/integration/test_cli_docs_diagnostics.py`

### Implementation for User Story 3

- [X] T057 [US3] 引入标准库 `argparse` 命令解析框架并实现 CLI 顶层入口、全局参数、输出模式和日志级别参数，在 `mcp-platform/src/cli/main.py`
- [X] T058 [US3] 实现 CLI 命令定义注册表，集中声明服务、配置、文档、报告、机器人、docs 和 diagnostics 命令元数据，在 `mcp-platform/src/cli/registry.py`
- [X] T059 [US3] 实现 CLI 执行上下文、目标服务发现、鉴权 Header、trace_id 和本地/全局/standalone 模式识别，在 `mcp-platform/src/cli/context.py`
- [X] T060 [US3] 实现 HTTP 客户端，封装 `/mcp/tools/call`、`/health`、`/ready`、`/internal/*` 和 docs `/openapi.json` 调用，在 `mcp-platform/src/cli/client.py`
- [X] T061 [US3] 实现 CLI 参数校验器，覆盖必填项、平台枚举、端口范围、文件路径、JSON 文件、敏感字段和冲突参数，在 `mcp-platform/src/cli/validators.py`
- [X] T062 [US3] 实现 CLI 统一结果、错误映射、退出码和友好错误提示，在 `mcp-platform/src/cli/output.py` 和 `mcp-platform/src/cli/errors.py`
- [X] T063 [US3] 注册并实现服务运维类终端命令 `service status/start/stop/restart/health/ready/cleanup`，在 `mcp-platform/src/cli/commands/service.py`
- [X] T064 [US3] 实现平台配置和环境变量快速配置命令 `config init/set/show/validate/credential-status`，在 `mcp-platform/src/cli/commands/config.py` 和 `mcp-platform/src/cli/config_writer.py`
- [X] T065 [US3] 实现交互式配置流程，支持钉钉和飞书密钥快速录入、敏感输入隐藏、冲突确认和取消语义，在 `mcp-platform/src/cli/interactive.py`
- [X] T066 [US3] 对接 MCP Tool 实现文档 CLI 业务命令 `document create/edit/table/permission/move/export/export-status`，在 `mcp-platform/src/cli/commands/document.py`
- [X] T067 [US3] 对接 MCP Tool 实现报告 CLI 业务命令 `report generate/status`，在 `mcp-platform/src/cli/commands/report.py`
- [X] T068 [US3] 对接 MCP Tool 实现机器人 CLI 业务命令 `robot send/broadcast/history`，在 `mcp-platform/src/cli/commands/robot.py`
- [X] T069 [US3] 开发 Swagger 文档服务启停和配置管理 CLI 指令 `docs status/enable/disable/port/path/openapi`，在 `mcp-platform/src/cli/commands/docs.py`
- [X] T070 [US3] 实现日志查看、连通性检测、权限自检和最近失败请求诊断命令，在 `mcp-platform/src/cli/commands/diagnostics.py`
- [X] T071 [US3] 编写 CLI 内置中文帮助、参数提示、风险提示、错误提示和示例命令文本，在 `mcp-platform/src/cli/help_text.py`
- [X] T072 [US3] 完成 CLI 本地调用与全局调用适配，配置 `project.scripts` 入口 `mcp-platform = "src.cli.main:main"`，在 `mcp-platform/pyproject.toml`
- [X] T073 [US3] 更新 quickstart 中 CLI 本地调用、全局调用、静默模式、Swagger 管理和业务命令示例，在 `specs/003-cli-mcp-tools/quickstart.md`

**Checkpoint**: User Story 3 的 CLI 可独立通过本地命令、全局命令、契约测试和场景联调验收。

---

## Phase 7: User Story 4 - CLI、MCP 与 Swagger 三入口一致性 (Priority: P4)

**Goal**: 确保 CLI、MCP 和 Swagger 三种入口共享同一业务能力、配置来源、权限规则、错误语义、日志审计和 trace 行为。

**Independent Test**: 对同一业务动作分别通过 CLI、MCP Tool 和 Swagger Try it out 执行，比较输入语义、输出字段、错误码、权限失败、审计日志和数据结果。

### Tests for User Story 4

- [X] T074 [P] [US4] 编写三入口文档创建一致性测试，比较 CLI、MCP、Swagger 的成功响应、trace_id 和审计记录，在 `mcp-platform/tests/integration/test_entrypoint_consistency.py`
- [X] T075 [P] [US4] 编写三入口权限失败一致性测试，比较权限不足时的错误码、错误消息、退出码和 next_steps，在 `mcp-platform/tests/integration/test_entrypoint_permission_consistency.py`
- [X] T076 [P] [US4] 编写配置状态一致性测试，验证 CLI 修改 Swagger 端口或平台配置后 MCP 服务和 Swagger 页面可观察同一状态，在 `mcp-platform/tests/integration/test_entrypoint_config_consistency.py`

### Implementation for User Story 4

- [X] T077 [US4] 增加共享契约断言工具，统一读取 `TOOLS`、CLI 命令注册表和 OpenAPI paths 对齐关系，在 `mcp-platform/tests/helpers/entrypoint_contracts.py`
- [X] T078 [US4] 调整 CLI 业务命令输出，使 `data`、`error.code`、`error.message` 和 `trace_id` 与 MCP/Swagger 语义一致，在 `mcp-platform/src/cli/output.py` 和 `mcp-platform/src/cli/client.py`
- [X] T079 [US4] 调整 Swagger Try it out 代理和 CLI 客户端的鉴权、trace 和审计 Header 透传保持一致，在 `mcp-platform/src/docs/proxy.py` 和 `mcp-platform/src/cli/client.py`
- [X] T080 [US4] 调整配置写入后的状态提示，明确即时生效、需要刷新和需要重启三种语义，在 `mcp-platform/src/cli/config_writer.py`、`mcp-platform/src/cli/commands/docs.py`、`mcp-platform/src/core/config.py`

**Checkpoint**: 三入口一致性达到规格成功标准，CLI 没有形成第二套业务系统。

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: 完成整体单元测试、双平台联调、CLI 全命令自测、性能验证、部署文档和中文文档约束检查。

- [X] T081 [P] 补齐 CLI 全命令自测脚本，覆盖帮助、服务、配置、文档、报告、机器人、docs、diagnostics 和 quiet/json 输出，在 `mcp-platform/tests/integration/test_cli_all_commands_smoke.py`
- [X] T082 [P] 补齐双平台联调说明和 Mock/沙箱回退说明，在 `mcp-platform/docs/deployment.md` 和 `mcp-platform/docs/operations.md`
- [X] T083 [P] 编写 CLI 部署与分发文档，覆盖 `pip install -e .`、wheel 安装、全局调用、`--base-url`、`--config` 和独立分发边界，在 `mcp-platform/docs/cli.md`
- [X] T084 [P] 编写 Swagger 与 CLI 生产环境安全配置说明，覆盖 Swagger 禁用策略、Try it out 风险、密钥脱敏和真实写操作确认，在 `mcp-platform/docs/security.md`
- [X] T085 [P] 编写 CLI 性能测试，验证帮助和参数校验 P95 <= 300ms、状态检查 P95 <= 2s、业务调用额外开销 <= 500ms，在 `mcp-platform/tests/performance/test_cli_perf.py`
- [X] T086 运行完整单元测试、契约测试、集成测试和性能测试，并记录结果摘要，在 `specs/003-cli-mcp-tools/verification.md`
- [X] T087 运行 ruff 和格式检查，修复 CLI、业务、Swagger 和测试代码风格问题，在 `mcp-platform/src` 和 `mcp-platform/tests`
- [X] T088 验证新增需求、计划、任务、清单、README、接口文档、部署文档、代码注释和文档字符串均为中文，协议字段、命令、路径和代码标识符保留原文，在 `.github/copilot-instructions.md` 和 `specs/003-cli-mcp-tools/tasks.md`
- [X] T089 更新 README 或项目入口文档，说明 MCP、Swagger、CLI 三入口定位和调用优先级，在 `mcp-platform/README.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 Setup**: 无依赖，可立即开始。
- **Phase 2 Foundational**: 依赖 Phase 1，阻塞全部用户故事。
- **Phase 3 US1 Core Business**: 依赖 Phase 2，保持原有业务开发优先级。
- **Phase 4 US1 MCP Entry**: 依赖 Phase 3，保持 MCP 统一入口在 Swagger 与 CLI 之前完成。
- **Phase 5 US2 Swagger**: 依赖 Phase 4，保持 Swagger 开发顺序与优先级不变。
- **Phase 6 US3 CLI**: 依赖 Phase 5，作为新增独立 CLI 阶段追加。
- **Phase 7 US4 Consistency**: 依赖 Phase 6，用于验证 CLI、MCP、Swagger 三入口一致性。
- **Phase 8 Polish**: 依赖所选用户故事完成，执行整体测试、双平台联调和文档收尾。

### User Story Dependencies

- **US1 (P1)**: MVP，包含核心业务逻辑和 MCP 统一入口；不依赖其他用户故事。
- **US2 (P2)**: 依赖 US1 的 MCP Tool 注册表和 `/mcp/tools/call`，但作为 Swagger 附属服务独立验收。
- **US3 (P3)**: 依赖 US1 和 US2 的业务/MCP/Swagger 契约，作为新增 CLI 独立阶段开发。
- **US4 (P4)**: 依赖 US1、US2、US3，用于最终三入口一致性治理。

### Within Each User Story

- 测试任务先于实现任务；新增测试应先运行并确认失败，再实现功能。
- 模型和端口先于服务；服务先于路由和入口；入口先于 Swagger/CLI 调用封装。
- CLI 内部顺序：基础框架 → 命令注册 → 上下文和客户端 → 校验和输出 → 运维命令 → 配置命令 → 业务命令 → Swagger 命令 → 帮助和分发 → 自测联调。
- 有副作用命令必须在实现前确认权限、审计、trace 和风险提示路径。

---

## Parallel Execution Examples

### User Story 1

```text
可并行执行：
- T016 文档服务单元测试 in mcp-platform/tests/unit/test_document_service.py
- T017 报告服务单元测试 in mcp-platform/tests/unit/test_report_service.py
- T018 机器人分流单元测试 in mcp-platform/tests/unit/test_command_parser.py and mcp-platform/tests/unit/test_state_machine.py
- T021 文档端口模型 in mcp-platform/src/ports/document_port.py
- T022 报告端口模型 in mcp-platform/src/ports/report_port.py
- T023 机器人端口模型 in mcp-platform/src/ports/robot_port.py
```

### User Story 2

```text
可并行执行：
- T039 Swagger 配置单元测试 in mcp-platform/tests/unit/test_swagger_docs_config.py
- T040 OpenAPI builder 单元测试 in mcp-platform/tests/unit/test_openapi_builder.py
- T041 Swagger 契约测试 in mcp-platform/tests/contract/test_swagger_docs_contract.py
- T043 Swagger 元数据 in mcp-platform/src/docs/metadata.py
```

### User Story 3

```text
可并行执行：
- T048 CLI parser 单元测试 in mcp-platform/tests/unit/test_cli_parser.py
- T049 CLI validators 单元测试 in mcp-platform/tests/unit/test_cli_validators.py
- T050 CLI output 单元测试 in mcp-platform/tests/unit/test_cli_output.py
- T063 service 命令 in mcp-platform/src/cli/commands/service.py
- T066 document 命令 in mcp-platform/src/cli/commands/document.py
- T067 report 命令 in mcp-platform/src/cli/commands/report.py
- T068 robot 命令 in mcp-platform/src/cli/commands/robot.py
```

### User Story 4

```text
可并行执行：
- T074 三入口文档创建一致性测试 in mcp-platform/tests/integration/test_entrypoint_consistency.py
- T075 三入口权限失败一致性测试 in mcp-platform/tests/integration/test_entrypoint_permission_consistency.py
- T076 配置状态一致性测试 in mcp-platform/tests/integration/test_entrypoint_config_consistency.py
```

---

## Implementation Strategy

### MVP First (US1 Only)

1. 完成 Phase 1 Setup。
2. 完成 Phase 2 Foundational。
3. 完成 Phase 3 核心业务逻辑。
4. 完成 Phase 4 MCP 统一服务入口。
5. 停止并验证：MCP Tool 清单、文档/报告/机器人典型调用、错误结构和审计日志。

### Incremental Delivery

1. Setup + Foundational → 基础可用。
2. US1 Core Business + MCP → 原有业务和 MCP MVP 可用。
3. US2 Swagger → 网页文档和 Try it out 可用。
4. US3 CLI → 新增终端工具可用。
5. US4 Consistency → 三入口一致性治理完成。
6. Polish → 单元测试、联调、部署文档和中文约束收尾。

### Parallel Team Strategy

1. 团队先共同完成 Phase 1 和 Phase 2。
2. 业务开发负责 Phase 3，平台入口开发负责 Phase 4，Swagger 开发在 Phase 4 稳定后进入 Phase 5。
3. CLI 开发在 Phase 5 后启动 Phase 6，可由不同开发者分别承担 service/config/business/docs/diagnostics 命令。
4. 测试和文档人员并行准备 Phase 8 的联调脚本、部署文档和验收记录。

---

## Notes

- `[P]` 表示任务修改不同文件且不依赖尚未完成任务，可并行执行。
- `[US1]`、`[US2]`、`[US3]`、`[US4]` 分别映射到 `spec.md` 的四个用户故事。
- CLI 使用 Python 标准库 `argparse`，不得为了命令解析新增运行时依赖。
- CLI 业务命令必须通过 `/mcp/tools/call` 或既有服务内置接口，不得直接绕过服务层和审计边界。
- 新增或实质修改的需求、任务、README、接口文档、部署文档、代码注释和文档字符串必须使用中文；协议字段、命令、路径、包名和代码标识符保留原文。

