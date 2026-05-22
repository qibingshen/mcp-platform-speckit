# Tasks: 智能测试中心

**Input**: Design documents from `/specs/004-smart-test-center/`  
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md  
**Tests**: 本功能规格和验收清单明确要求契约测试、集成测试、回归测试、安全测试与性能指标验证，因此每个用户故事均包含先行测试任务。  
**Organization**: 任务按用户故事组织，确保每个故事可独立实现、独立验证，并且不改变原有双平台文档、报告、机器人、Swagger 在线文档服务和 CLI 行为。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可并行执行，前提是任务使用不同文件且不依赖尚未完成的任务。
- **[Story]**: 用户故事阶段任务必须标记 `[US1]`、`[US2]` 等；Setup、Foundational、Polish 阶段不使用故事标记。
- 每个任务描述都包含明确文件路径，便于直接分派给开发者或 LLM agent。

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 建立智能测试中心的目录、依赖和基础工程入口，不改变原有能力域。

- [X] T001 Update Python dependencies for PyYAML/httpx/Playwright test support in mcp-platform/pyproject.toml
- [X] T002 [P] Create smart test service package structure in mcp-platform/src/services/test_engines/__init__.py
- [X] T003 [P] Create smart test schema package in mcp-platform/src/schemas/test.py
- [X] T004 [P] Create smart test CLI command module in mcp-platform/src/cli/commands/test.py
- [X] T005 [P] Create smart test router module in mcp-platform/src/router/test_router.py
- [X] T006 [P] Create smart test ORM module in mcp-platform/src/models/test_task.py
- [X] T007 [P] Create smart test repository module in mcp-platform/src/storage/test_repository.py
- [ ] T008 [P] Create smart test unit test placeholders in mcp-platform/tests/unit/test_test_service.py
- [ ] T009 [P] Create smart test contract test placeholders in mcp-platform/tests/contract/test_smart_test_mcp_tools.py

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 完成所有用户故事共享的配置、持久化、状态机、服务注入和安全边界。

**CRITICAL**: 本阶段完成前不得开始任何用户故事实现。

- [ ] T010 Define test center configuration models and safety limits in mcp-platform/src/core/config.py
- [X] T011 [P] Define Pydantic request/response schemas for test tasks, reports, delivery, and control in mcp-platform/src/schemas/test.py
- [ ] T012 [P] Define SQLAlchemy models for TestTask, TestConfiguration, ParsedEndpoint, EndpointDependency, TestExecutionResult, PerformanceMetrics, UIAutomationScenario, AIAnalysisLog, TestReport, ReportDeliveryRecord, and TestSchedule in mcp-platform/src/models/test_task.py
- [X] T013 Register smart test ORM models for metadata discovery in mcp-platform/src/models/__init__.py
- [X] T014 Create Alembic migration for smart test tables in mcp-platform/migrations/versions/0004_smart_test_center.py
- [X] T015 Implement TestRepository CRUD, status updates, result persistence, report persistence, delivery persistence, and history filters in mcp-platform/src/storage/test_repository.py
- [ ] T016 [P] Implement shared URL, enum, pagination, and sensitive-field validation helpers in mcp-platform/src/schemas/test.py
- [ ] T017 Implement TestService skeleton with async task lifecycle, status transitions, trace_id propagation, and audit logging in mcp-platform/src/services/test_service.py
- [ ] T018 Implement background task orchestration and cancellation hooks in mcp-platform/src/services/test_service.py
- [X] T019 Implement production-risk policy and destructive endpoint guard helpers in mcp-platform/src/services/test_service.py
- [X] T020 Implement shared HTTP execution core with timeout, retry, response summary, duration capture, and sensitive header redaction in mcp-platform/src/services/test_engines/http_executor.py
- [ ] T021 Implement LLMService skeleton with APIKey reference handling, retry, timeout, rate-limit handling, cache lookup, prompt template dispatch, degraded fallback, and redacted logging in mcp-platform/src/services/llm_service.py
- [X] T022 Implement TestReportService skeleton with report rendering, local persistence hooks, and delivery orchestration placeholders in mcp-platform/src/services/test_report_service.py
- [X] T023 Register TestRepository, LLMService, TestReportService, and TestService in mcp-platform/src/container.py
- [X] T024 Include smart test router in FastAPI application startup without changing existing routes in mcp-platform/src/main.py
- [ ] T025 Add foundational unit tests for state transitions and safety limits in mcp-platform/tests/unit/test_test_service.py
- [ ] T026 Add foundational unit tests for repository persistence and history filters in mcp-platform/tests/unit/test_test_repository.py
- [ ] T027 Add regression test asserting existing document/report/robot/Swagger/CLI tools remain registered in mcp-platform/tests/integration/test_existing_capabilities_regression.py

**Checkpoint**: 基础设施完成，所有用户故事可以开始并行实现。

---

## Phase 3: User Story 1 - 统一配置并发起测试任务 (Priority: P1) - MVP

**Goal**: 用户可通过统一入口选择测试类型、环境、并发、超时、重试、推送和文档归档配置，并创建可查询的测试任务。

**Independent Test**: 使用 MCP、HTTP 或 CLI 创建一个 `swagger`、`performance` 或 `ui` 类型任务，确认配置被保存、状态可查询、原有功能入口不受影响。

### Tests for User Story 1

- [X] T028 [P] [US1] Add MCP contract tests for test.run and test.get_task schemas in mcp-platform/tests/contract/test_smart_test_mcp_tools.py
- [ ] T029 [P] [US1] Add HTTP contract tests for POST /api/v1/tests/tasks and GET /api/v1/tests/tasks/{task_id} in mcp-platform/tests/contract/test_smart_test_http_api.py
- [X] T030 [P] [US1] Add CLI contract tests for test run and test status arguments in mcp-platform/tests/contract/test_smart_test_cli_contract.py
- [ ] T031 [P] [US1] Add integration test for task creation via MCP/CLI/HTTP producing consistent persisted configuration in mcp-platform/tests/integration/test_smart_test_entrypoint_consistency.py

### Implementation for User Story 1

- [X] T032 [US1] Implement task creation validation for test_types, target_url, environment, concurrency, timeout, retry, push, document, and report_mode in mcp-platform/src/services/test_service.py
- [X] T033 [US1] Implement TestConfiguration normalization and default application in mcp-platform/src/services/test_service.py
- [X] T034 [US1] Implement persisted task creation and initial status transition in mcp-platform/src/storage/test_repository.py
- [X] T035 [US1] Implement task detail and progress summary retrieval in mcp-platform/src/services/test_service.py
- [ ] T036 [US1] Implement HTTP endpoints for task create, task list, and task detail in mcp-platform/src/router/test_router.py
- [X] T037 [US1] Register MCP tools test.run and test.get_task metadata in mcp-platform/src/router/mcp_router.py
- [X] T038 [US1] Dispatch MCP tools test.run and test.get_task to TestService in mcp-platform/src/router/mcp_router.py
- [X] T039 [US1] Register CLI commands test run and test status in mcp-platform/src/cli/registry.py
- [X] T040 [US1] Implement CLI command handlers for test run and test status in mcp-platform/src/cli/commands/test.py
- [ ] T041 [US1] Add structured logs for task creation, source entrypoint, configuration summary, and trace_id in mcp-platform/src/services/test_service.py
- [ ] T042 [US1] Update quickstart examples for unified configuration entrypoints in specs/004-smart-test-center/quickstart.md
- [ ] T043 [US1] Verify original document/report/robot/Swagger/CLI regression suite still passes using mcp-platform/tests/integration/test_existing_capabilities_regression.py

**Checkpoint**: US1 可独立演示并作为 MVP 交付。

---

## Phase 4: User Story 2 - Swagger 接口自动化测试与业务流分析 (Priority: P1)

**Goal**: 用户传入 Swagger/OpenAPI 在线地址后，系统解析接口、生成用例、分析业务依赖并执行单接口和组合接口测试。

**Independent Test**: 使用一个可访问 OpenAPI 文档地址创建 `swagger` 任务，确认接口清单、用例、执行结果、异常记录、依赖分析和调用建议均生成。

### Tests for User Story 2

- [ ] T044 [P] [US2] Add unit tests for OpenAPI 3.x and Swagger 2.0 parsing in mcp-platform/tests/unit/test_swagger_parser.py
- [ ] T045 [P] [US2] Add unit tests for parsed endpoint risk classification and skip reasons in mcp-platform/tests/unit/test_swagger_parser.py
- [ ] T046 [P] [US2] Add unit tests for API request construction, retry, timeout, and response summary in mcp-platform/tests/unit/test_api_engine.py
- [ ] T047 [P] [US2] Add integration test for Swagger task parsing and API execution with mocked target service in mcp-platform/tests/integration/test_smart_test_task_lifecycle.py
- [ ] T048 [P] [US2] Add unit tests for AI flow analysis and dependency mapping response parsing in mcp-platform/tests/unit/test_llm_service.py

### Implementation for User Story 2

- [X] T049 [US2] Implement online Swagger/OpenAPI document fetching with httpx, network reachability diagnostics, retry, and recoverable errors in mcp-platform/src/services/test_engines/swagger_parser.py
- [X] T050 [US2] Implement YAML/JSON structured parsing for online Swagger/OpenAPI and local JSON/YAML files, covering paths, methods, parameters, request bodies, responses, and descriptions in mcp-platform/src/services/test_engines/swagger_parser.py
- [ ] T051 [US2] Persist ParsedEndpoint records and parse failures in mcp-platform/src/storage/test_repository.py
- [ ] T052 [US2] Implement API test case generation for connectivity, normal parameters, and abnormal parameters in mcp-platform/src/services/test_engines/api_engine.py
- [X] T053 [US2] Implement single API execution using shared HTTP executor in mcp-platform/src/services/test_engines/api_engine.py
- [ ] T054 [US2] Implement multi-endpoint flow execution and dependency value propagation in mcp-platform/src/services/test_engines/api_engine.py
- [ ] T055 [US2] Implement LLM prompts for business logic, field meaning, dependency, and combined flow analysis in mcp-platform/src/services/llm_service.py
- [ ] T056 [US2] Persist EndpointDependency and AIAnalysisLog records for Swagger analysis in mcp-platform/src/storage/test_repository.py
- [X] T057 [US2] Wire Swagger parser, API engine, and LLM analysis into TestService task execution for swagger test_types in mcp-platform/src/services/test_service.py
- [ ] T058 [US2] Add Swagger testing summary fields to task detail responses in mcp-platform/src/schemas/test.py

**Checkpoint**: US2 可在不依赖性能和页面自动化的情况下独立完成 Swagger 接口测试闭环。

---

## Phase 5: User Story 5 - 统一报告、推送、归档与历史管理 (Priority: P1)

**Goal**: 任一测试任务完成后生成统一报告，可推送钉钉/飞书群、保存在线文档、查询历史并导出。

**Independent Test**: 使用 mock 测试结果生成报告，选择钉钉或飞书投递方式，确认报告内容、投递记录、在线文档 URL 和历史查询可用。

### Tests for User Story 5

- [ ] T059 [P] [US5] Add unit tests for brief, full, and custom test report rendering in mcp-platform/tests/unit/test_test_report_service.py
- [ ] T060 [P] [US5] Add unit tests verifying reports distinguish factual results from AI recommendations in mcp-platform/tests/unit/test_test_report_service.py
- [ ] T061 [P] [US5] Add integration tests for report generation and local persistence in mcp-platform/tests/integration/test_smart_test_report_delivery.py
- [ ] T062 [P] [US5] Add integration tests for robot push through existing RobotService mocks in mcp-platform/tests/integration/test_smart_test_report_delivery.py
- [ ] T063 [P] [US5] Add integration tests for online document archive through existing DocumentService mocks in mcp-platform/tests/integration/test_smart_test_report_delivery.py
- [ ] T064 [P] [US5] Add HTTP and MCP contract tests for test.list_reports and test.deliver_report in mcp-platform/tests/contract/test_smart_test_http_api.py

### Implementation for User Story 5

- [ ] T065 [US5] Implement report data aggregation from task, execution results, performance metrics, UI scenarios, and AI analysis logs in mcp-platform/src/services/test_report_service.py
- [ ] T066 [US5] Implement Chinese brief report template with summary-first structure in mcp-platform/src/templates/test_report_brief.md.j2
- [ ] T067 [US5] Implement Chinese full report template with overview, scenarios, steps, statistics, exceptions, AI analysis, suggestions, appendix, and automatic section splitting for long content in mcp-platform/src/templates/test_report_full.md.j2
- [ ] T068 [US5] Implement custom report dimension filtering in mcp-platform/src/services/test_report_service.py
- [ ] T069 [US5] Persist TestReport records and local markdown export path in mcp-platform/src/storage/test_repository.py
- [ ] T070 [US5] Implement report delivery to DingTalk and Feishu robot groups using existing RobotService with retry, summary-only group messages, and local report fallback in mcp-platform/src/services/test_report_service.py
- [ ] T071 [US5] Implement report archive to DingTalk and Feishu online documents using existing DocumentService with retry and local report fallback in mcp-platform/src/services/test_report_service.py
- [X] T072 [US5] Persist ReportDeliveryRecord success, failure, retry target, message_id, doc_url, and error_message in mcp-platform/src/storage/test_repository.py
- [X] T073 [US5] Implement HTTP endpoints for report list and report delivery in mcp-platform/src/router/test_router.py
- [X] T074 [US5] Register and dispatch MCP tools test.list_reports and test.deliver_report in mcp-platform/src/router/mcp_router.py
- [X] T075 [US5] Register CLI commands test reports and test deliver in mcp-platform/src/cli/registry.py
- [X] T076 [US5] Implement CLI command handlers for test reports and test deliver in mcp-platform/src/cli/commands/test.py
- [X] T077 [US5] Trigger report generation and optional delivery after task completion in mcp-platform/src/services/test_service.py
- [ ] T078 [US5] Add report and delivery examples to specs/004-smart-test-center/quickstart.md

**Checkpoint**: US5 将任意测试结果转化为可协作、可归档、可查询的交付物。

---

## Phase 6: User Story 3 - 接口性能测试与瓶颈分析 (Priority: P2)

**Goal**: 用户可配置并发、持续时间和请求总量，执行性能测试并得到 QPS、RT、TP90、TP95、TP99、成功率、错误率和吞吐量分析。

**Independent Test**: 针对一个稳定接口创建 `performance` 任务，确认性能样本、聚合指标、错误分布和 AI 瓶颈建议可查询并进入报告。

### Tests for User Story 3

- [ ] T079 [P] [US3] Add unit tests for performance metric calculations including QPS, RT, TP90, TP95, TP99, success rate, error rate, and throughput in mcp-platform/tests/unit/test_performance_metrics.py
- [ ] T080 [P] [US3] Add unit tests for concurrency, duration, request_total, timeout, and retry scheduling in mcp-platform/tests/unit/test_performance_engine.py
- [ ] T081 [P] [US3] Add integration test for a bounded performance task against a mocked endpoint in mcp-platform/tests/integration/test_smart_test_task_lifecycle.py
- [ ] T082 [P] [US3] Add unit tests for performance AI analysis prompt parsing in mcp-platform/tests/unit/test_llm_service.py

### Implementation for User Story 3

- [X] T083 [US3] Implement performance engine concurrency scheduler with forced test-environment validation, safety caps, and rate limiting in mcp-platform/src/services/test_engines/performance_engine.py
- [X] T084 [US3] Implement duration_seconds and request_total stop conditions in mcp-platform/src/services/test_engines/performance_engine.py
- [X] T085 [US3] Capture performance samples through shared HTTP executor in mcp-platform/src/services/test_engines/performance_engine.py
- [X] T086 [US3] Implement QPS, RT average/min/max, latency average, TP90, TP95, TP99, success rate, error rate, and throughput aggregation in mcp-platform/src/services/test_engines/performance_engine.py
- [X] T087 [US3] Persist PerformanceMetrics records and sample summaries in mcp-platform/src/storage/test_repository.py
- [ ] T088 [US3] Implement LLM performance bottleneck analysis and optimization suggestions in mcp-platform/src/services/llm_service.py
- [X] T089 [US3] Wire performance engine into TestService task execution for performance test_types in mcp-platform/src/services/test_service.py
- [X] T090 [US3] Add performance summary fields to report aggregation in mcp-platform/src/services/test_report_service.py
- [ ] T091 [US3] Add performance quickstart validation notes in specs/004-smart-test-center/quickstart.md

**Checkpoint**: US3 可独立验证接口承载能力，并将性能指标纳入统一报告。

---

## Phase 7: User Story 4 - 页面自动化测试与场景生成 (Priority: P2)

**Goal**: 用户输入页面 URL 和测试需求后，大模型生成页面场景，系统执行点击、输入、跳转、表单、弹窗、断言和截图，并输出步骤级结果。

**Independent Test**: 使用一个可访问页面和简短需求创建 `ui` 任务，确认场景生成、步骤执行、截图、错误日志、加载性能和兼容性建议进入报告。

### Tests for User Story 4

- [ ] T092 [P] [US4] Add unit tests for UI scenario schema validation and risk flags in mcp-platform/tests/unit/test_ui_engine.py
- [ ] T093 [P] [US4] Add unit tests for LLM-generated UI scenario parsing in mcp-platform/tests/unit/test_llm_service.py
- [ ] T094 [P] [US4] Add unit tests for Playwright runtime missing error handling in mcp-platform/tests/unit/test_ui_engine.py
- [ ] T095 [P] [US4] Add integration test for mocked UI task step execution and screenshot references in mcp-platform/tests/integration/test_smart_test_task_lifecycle.py

### Implementation for User Story 4

- [X] T096 [US4] Implement UI scenario generation prompts for URL and requirement input in mcp-platform/src/services/llm_service.py
- [X] T097 [US4] Implement UIAutomationScenario persistence and review_status defaults in mcp-platform/src/storage/test_repository.py
- [X] T098 [US4] Implement Playwright runtime adapter with explicit missing-runtime errors in mcp-platform/src/services/test_engines/ui_engine.py
- [ ] T099 [US4] Implement page navigation, intelligent locator resolution, click, input, jump, form, dialog, assertion, retry, exception capture, and screenshot step execution in mcp-platform/src/services/test_engines/ui_engine.py
- [ ] T100 [US4] Capture step result, error log, loading performance, screenshot_path, and compatibility suggestion data in mcp-platform/src/services/test_engines/ui_engine.py
- [X] T101 [US4] Persist UI step TestExecutionResult records in mcp-platform/src/storage/test_repository.py
- [X] T102 [US4] Wire UI engine into TestService task execution for ui test_types in mcp-platform/src/services/test_service.py
- [ ] T103 [US4] Add UI automation report sections for steps, screenshots, failures, and compatibility suggestions in mcp-platform/src/services/test_report_service.py
- [ ] T104 [US4] Add UI quickstart validation notes in specs/004-smart-test-center/quickstart.md

**Checkpoint**: US4 可独立验证真实页面路径，并与接口/性能测试共享任务和报告体系。

---

## Phase 8: User Story 6 - 任务控制与定时批量测试 (Priority: P3)

**Goal**: 用户可暂停、终止、重测和配置定时批量测试，并在历史记录中追踪状态变化和重测关系。

**Independent Test**: 创建长耗时或定时任务，执行 pause、terminate、retry 和调度触发，确认状态、审计日志、parent_task_id 和历史查询准确。

### Tests for User Story 6

- [ ] T105 [P] [US6] Add MCP contract tests for test.control pause, terminate, and retry in mcp-platform/tests/contract/test_smart_test_mcp_tools.py
- [ ] T106 [P] [US6] Add HTTP contract tests for POST /api/v1/tests/tasks/{task_id}/control in mcp-platform/tests/contract/test_smart_test_http_api.py
- [ ] T107 [P] [US6] Add CLI contract tests for test control arguments in mcp-platform/tests/contract/test_smart_test_cli_contract.py
- [ ] T108 [P] [US6] Add integration tests for pause, terminate, retry, and parent_task_id linkage in mcp-platform/tests/integration/test_smart_test_task_lifecycle.py
- [ ] T109 [P] [US6] Add unit tests for TestSchedule validation and trigger conversion in mcp-platform/tests/unit/test_test_schedule.py

### Implementation for User Story 6

- [ ] T110 [US6] Implement pause and terminate status transitions with cancellation signaling in mcp-platform/src/services/test_service.py
- [ ] T111 [US6] Implement retry by cloning reusable configuration into a new TestTask with parent_task_id in mcp-platform/src/services/test_service.py
- [ ] T112 [US6] Implement task control persistence and operation audit fields in mcp-platform/src/storage/test_repository.py
- [X] T113 [US6] Implement HTTP control endpoint in mcp-platform/src/router/test_router.py
- [X] T114 [US6] Register and dispatch MCP tool test.control in mcp-platform/src/router/mcp_router.py
- [X] T115 [US6] Register CLI command test control in mcp-platform/src/cli/registry.py
- [X] T116 [US6] Implement CLI command handler for test control in mcp-platform/src/cli/commands/test.py
- [ ] T117 [US6] Implement TestSchedule creation and APScheduler trigger registration in mcp-platform/src/services/test_service.py
- [ ] T118 [US6] Persist TestSchedule records and scheduled execution history in mcp-platform/src/storage/test_repository.py
- [ ] T119 [US6] Add control and scheduling quickstart notes in specs/004-smart-test-center/quickstart.md

**Checkpoint**: US6 可作为长期运维增强交付，不阻塞 P1/P2 核心测试闭环。

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: 完成跨故事质量门控、文档同步、安全加固和快速验证。

- [ ] T120 [P] Update smart test implementation notes and Chinese examples in specs/004-smart-test-center/quickstart.md
- [ ] T121 [P] Verify generated documentation and added comments/docstrings use Chinese prose while preserving protocol fields, commands, paths, and code identifiers in mcp-platform/src/services/test_service.py
- [ ] T122 [P] Add security tests for APIKey redaction, token redaction, production risk policy, and destructive endpoint skipping in mcp-platform/tests/unit/test_smart_test_security.py
- [ ] T123 [P] Add regression tests confirming existing CLI command registry entries are unchanged in mcp-platform/tests/contract/test_existing_cli_contract.py
- [ ] T124 [P] Add regression tests confirming existing MCP tool registry entries are unchanged in mcp-platform/tests/contract/test_existing_mcp_contract.py
- [X] T125 Run Ruff validation for smart test modules using mcp-platform/src/services/test_service.py and mcp-platform/tests/unit/test_test_service.py
- [X] T126 Run full pytest suite for smart test and regression coverage using mcp-platform/tests
- [ ] T127 Validate quickstart MCP, CLI, and HTTP examples against running service using specs/004-smart-test-center/quickstart.md
- [ ] T128 Review tasks-to-acceptance traceability against specs/004-smart-test-center/checklists/acceptance.md
- [ ] T129 [P] Add risk mitigation tests for LLM retry/degradation/cache, Swagger local file fallback, performance rate limiting, UI intelligent locator retry, long report splitting, and delivery retry fallback in mcp-platform/tests/integration/test_smart_test_risk_mitigation.py
- [ ] T130 Review risk mitigation traceability against specs/004-smart-test-center/plan.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 Setup**: 无依赖，可立即开始。
- **Phase 2 Foundational**: 依赖 Phase 1，完成前阻塞所有用户故事。
- **Phase 3 US1 (P1)**: 依赖 Phase 2，是 MVP 和三入口统一配置基础。
- **Phase 4 US2 (P1)**: 依赖 Phase 2，可与 US1 后半段并行，但 MCP/CLI/HTTP 入口集成依赖 US1。
- **Phase 5 US5 (P1)**: 依赖 Phase 2，可用 mock 结果先实现；真实测试完成后与 US2/US3/US4 汇合。
- **Phase 6 US3 (P2)**: 依赖 Phase 2 和共享 HTTP executor，可在 US2 后或并行开发。
- **Phase 7 US4 (P2)**: 依赖 Phase 2 和 LLMService，可与 US3 并行。
- **Phase 8 US6 (P3)**: 依赖 Phase 2 和 TestService 状态机，可在核心执行链稳定后实现。
- **Phase 9 Polish**: 依赖计划交付范围内的用户故事完成。

### User Story Dependencies

- **US1 统一配置并发起测试任务 (P1)**: 无其他故事依赖；建议作为 MVP。
- **US2 Swagger 接口自动化测试与业务流分析 (P1)**: 依赖基础配置和任务执行框架；报告可先使用基础摘要，后接 US5。
- **US5 统一报告、推送、归档与历史管理 (P1)**: 依赖 TestReportService 和仓储；可使用 mock 结果独立验证。
- **US3 接口性能测试与瓶颈分析 (P2)**: 依赖共享 HTTP executor；与 US2 共享执行核心但业务可独立测试。
- **US4 页面自动化测试与场景生成 (P2)**: 依赖 LLMService 和 UI engine；不依赖 Swagger 或性能测试。
- **US6 任务控制与定时批量测试 (P3)**: 依赖 TestService 状态机和历史持久化；不改变核心测试结果语义。

### Within Each User Story

- 测试任务必须先写，并在实现前失败。
- 数据模型和 schema 先于 service。
- service 先于 router/MCP/CLI dispatch。
- 引擎核心先于报告聚合。
- 每个故事完成后必须独立运行对应 contract/integration/unit 测试。

### Parallel Opportunities

- T002-T009 可并行创建基础文件。
- T011-T012、T016、T021-T022 可并行推进，但 T013-T015 依赖 T012。
- US1 的 T028-T031 可并行编写测试。
- US2 的 parser、api_engine、llm 测试和实现可由不同开发者并行处理不同文件。
- US3 和 US4 在 Foundational 完成后可并行，因为分别修改 performance_engine.py 与 ui_engine.py。
- US5 可用 mock 测试结果与 US2/US3/US4 并行开发报告渲染和投递。
- Polish 阶段 T120-T124 可并行，T125-T128 应在最后顺序执行。

---

## Parallel Example: User Story 1

```text
Task: "Add MCP contract tests for test.run and test.get_task schemas in mcp-platform/tests/contract/test_smart_test_mcp_tools.py"
Task: "Add HTTP contract tests for POST /api/v1/tests/tasks and GET /api/v1/tests/tasks/{task_id} in mcp-platform/tests/contract/test_smart_test_http_api.py"
Task: "Add CLI contract tests for test run and test status arguments in mcp-platform/tests/contract/test_smart_test_cli_contract.py"
```

## Parallel Example: User Story 2

```text
Task: "Implement online Swagger/OpenAPI document fetching with httpx and recoverable errors in mcp-platform/src/services/test_engines/swagger_parser.py"
Task: "Implement API test case generation for connectivity, normal parameters, and abnormal parameters in mcp-platform/src/services/test_engines/api_engine.py"
Task: "Implement LLM prompts for business logic, field meaning, dependency, and combined flow analysis in mcp-platform/src/services/llm_service.py"
```

## Parallel Example: User Story 5

```text
Task: "Implement Chinese brief report template in mcp-platform/src/templates/test_report_brief.md.j2"
Task: "Implement Chinese full report template with overview, scenarios, steps, statistics, exceptions, AI analysis, suggestions, and appendix in mcp-platform/src/templates/test_report_full.md.j2"
Task: "Add integration tests for robot push through existing RobotService mocks in mcp-platform/tests/integration/test_smart_test_report_delivery.py"
```

## Parallel Example: User Story 3 and User Story 4

```text
Task: "Implement performance engine concurrency scheduler with safety caps in mcp-platform/src/services/test_engines/performance_engine.py"
Task: "Implement Playwright runtime adapter with explicit missing-runtime errors in mcp-platform/src/services/test_engines/ui_engine.py"
Task: "Add unit tests for performance metric calculations including QPS, RT, TP90, TP95, TP99, success rate, error rate, and throughput in mcp-platform/tests/unit/test_performance_metrics.py"
Task: "Add unit tests for UI scenario schema validation and risk flags in mcp-platform/tests/unit/test_ui_engine.py"
```

---

## Implementation Strategy

### MVP First

1. Complete Phase 1 Setup.
2. Complete Phase 2 Foundational.
3. Complete Phase 3 US1 so unified configuration and task creation are usable.
4. Complete Phase 4 US2 for Swagger interface automation.
5. Complete enough of Phase 5 US5 to generate local reports.
6. Stop and validate MCP/CLI/HTTP quickstart plus existing feature regression tests.

### Incremental Delivery

1. Deliver US1: 统一配置、任务创建、状态查询。
2. Deliver US2: Swagger 解析、AI 业务流分析、接口自动化执行。
3. Deliver US5: 统一报告、群推送、在线文档归档、历史报告查询。
4. Deliver US3: 性能测试指标和瓶颈分析。
5. Deliver US4: 页面自动化场景生成和执行。
6. Deliver US6: 暂停、终止、重测、定时批量测试。

### Parallel Team Strategy

1. Team A: Foundation + US1 entrypoints.
2. Team B: US2 Swagger parser and API engine.
3. Team C: US5 report renderer and delivery integration.
4. Team D: US3 performance engine and US4 UI engine after shared HTTP/LLM foundations are stable.
5. Team E: US6 control/scheduling and regression hardening after state machine is stable.

## Notes

- `[P]` 任务表示不同文件或无未完成依赖，可并行执行。
- `[USx]` 标签映射到 spec.md 中的用户故事，便于验收追踪。
- 所有测试任务应先于对应实现任务完成，并确认先失败再实现。
- 任何涉及钉钉/飞书的平台操作必须复用现有 RobotService 或 DocumentService。
- 所有新增中文说明、文档和注释必须使用中文；协议字段、命令、路径和代码标识符保持原文。
- 不得修改项目宪法，不得破坏现有文档、报告、机器人、Swagger、CLI 验收。
