# Tasks: 双平台办公 MCP 服务与 Swagger 在线文档

**Input**: Design documents from `/specs/002-dual-platform-mcp-swagger/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The feature request explicitly requires full project unit self-test and dual-platform integration testing.

**Organization**: Tasks are grouped by setup/foundation and then by user story priority. The original core development order is preserved: project foundation → platform abstractions → DingTalk SDK/auth → Feishu SDK/auth → document operations → report rendering → robot logic → MCP service entry. Swagger tasks are appended as User Story 4.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 搭建项目基础工程，完成全局通用配置模块开发。

- [X] T001 Verify Python package metadata and required dependencies in mcp-platform/pyproject.toml
- [X] T002 [P] Verify local configuration example includes dual-platform placeholders in mcp-platform/config/config.yaml.example
- [X] T003 [P] Verify archive path configuration for DingTalk and Feishu in mcp-platform/config/archive.yml
- [X] T004 [P] Verify report template files exist for daily, weekly, and project reports in mcp-platform/config/templates/tpl_daily.yaml
- [X] T005 [P] Verify report template files exist for project progress reports in mcp-platform/config/templates/tpl_project.yaml
- [X] T006 [P] Verify robot command configuration exists in mcp-platform/config/robot_commands.yaml
- [X] T007 [P] Verify internal and external robot speech templates exist in mcp-platform/config/speech/internal.yaml
- [X] T008 [P] Verify external robot speech templates exist in mcp-platform/config/speech/external.yaml
- [X] T009 Update global runtime settings model for shared validation in mcp-platform/src/core/config.py
- [X] T010 Update project startup configuration loading paths in mcp-platform/src/main.py
- [X] T011 [P] Add unit tests for global configuration loading and validation in mcp-platform/tests/unit/test_config.py
- [X] T012 [P] Add unit tests for startup path resolution in mcp-platform/tests/unit/test_config.py

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 定义双平台通用抽象接口，统一规范文档、机器人、报告顶层调用方法；分别完成 DingTalk/Feishu SDK 对接与授权逻辑封装；建立统一错误、日志、存储和平台路由基础。

**Critical**: No user story work should begin until this phase is complete.

- [X] T013 Define or verify document platform abstraction methods in mcp-platform/src/ports/document_port.py
- [X] T014 [P] Define or verify report platform abstraction methods in mcp-platform/src/ports/report_port.py
- [X] T015 [P] Define or verify robot platform abstraction methods in mcp-platform/src/ports/robot_port.py
- [X] T016 [P] Verify shared port DTOs for document/report/robot operations in mcp-platform/src/ports/models.py
- [X] T017 Implement or verify DingTalk token fetcher and token refresh integration in mcp-platform/src/adapters/dingtalk/auth.py
- [X] T018 [P] Implement or verify DingTalk document adapter SDK binding in mcp-platform/src/adapters/dingtalk/document.py
- [X] T019 [P] Implement or verify DingTalk report adapter SDK binding in mcp-platform/src/adapters/dingtalk/report.py
- [X] T020 [P] Implement or verify DingTalk robot adapter SDK binding in mcp-platform/src/adapters/dingtalk/robot.py
- [X] T021 [P] Implement or verify DingTalk platform error mapping in mcp-platform/src/adapters/dingtalk/errors.py
- [X] T022 Implement or verify Feishu token fetcher and token refresh integration in mcp-platform/src/adapters/feishu/auth.py
- [X] T023 [P] Implement or verify Feishu document adapter SDK binding in mcp-platform/src/adapters/feishu/document.py
- [X] T024 [P] Implement or verify Feishu report adapter SDK binding in mcp-platform/src/adapters/feishu/report.py
- [X] T025 [P] Implement or verify Feishu robot adapter SDK binding in mcp-platform/src/adapters/feishu/robot.py
- [X] T026 [P] Implement or verify Feishu platform error mapping in mcp-platform/src/adapters/feishu/errors.py
- [X] T027 Implement adapter registry for platform lookup and equalized platform behavior in mcp-platform/src/services/registry.py
- [X] T028 Implement platform validation for all platform-bound calls in mcp-platform/src/router/platform_router.py
- [X] T029 Implement unified MCP error classes and response serialization in mcp-platform/src/core/errors.py
- [X] T030 [P] Implement structured JSON logging and trace propagation helpers in mcp-platform/src/core/logging.py
- [X] T031 [P] Implement trace id lifecycle helpers in mcp-platform/src/core/tracing.py
- [X] T032 Implement API key or bearer authentication hooks in mcp-platform/src/core/auth.py
- [X] T033 Implement database initialization and async session support in mcp-platform/src/storage/database.py
- [X] T034 [P] Implement audit log persistence model in mcp-platform/src/models/audit_log.py
- [X] T035 [P] Implement report task persistence model in mcp-platform/src/models/report_task.py
- [X] T036 [P] Implement robot conversation persistence model in mcp-platform/src/models/conversation.py
- [X] T037 [P] Add unit tests for DingTalk auth token refresh in mcp-platform/tests/unit/test_dingtalk_auth.py
- [X] T038 [P] Add unit tests for Feishu auth token refresh in mcp-platform/tests/unit/test_feishu_auth.py
- [X] T039 [P] Add contract tests for platform routing parity in mcp-platform/tests/contract/test_platform_routing.py
- [X] T040 Add foundational integration test for service health and app startup in mcp-platform/tests/integration/test_doc_lifecycle.py

**Checkpoint**: Foundation ready. Platform auth, abstractions, routing, config, logging, storage, and errors are available for all user stories.

---

## Phase 3: User Story 1 - 通过统一 MCP 调用双平台文档能力 (Priority: P1)

**Goal**: 实现双平台文档所有业务操作底层逻辑代码，并通过统一 MCP 契约完成新建、写入、修改、目录归类、权限查询、文件导出。

**Independent Test**: 使用相同 MCP Tool 调用格式分别对 DingTalk 和 Feishu 执行文档创建、编辑、目录归类、权限查询、导出，并验证响应字段和错误结构一致。

### Tests for User Story 1

- [X] T041 [P] [US1] Add document tool contract tests for create/edit/move/export schemas in mcp-platform/tests/contract/test_doc_tools.py
- [X] T042 [P] [US1] Add DingTalk document lifecycle integration tests in mcp-platform/tests/integration/test_doc_integration.py
- [X] T043 [P] [US1] Add Feishu document lifecycle integration tests in mcp-platform/tests/integration/test_feishu_doc_integration.py
- [X] T044 [P] [US1] Add document write performance test in mcp-platform/tests/performance/test_doc_write_perf.py

### Implementation for User Story 1

- [X] T045 [US1] Implement document create orchestration in mcp-platform/src/services/document_service.py
- [X] T046 [US1] Implement document content edit orchestration in mcp-platform/src/services/document_service.py
- [X] T047 [US1] Implement table insertion orchestration in mcp-platform/src/services/document_service.py
- [X] T048 [US1] Implement document permission query or mutation orchestration in mcp-platform/src/services/document_service.py
- [X] T049 [US1] Implement document directory move/archive orchestration in mcp-platform/src/services/document_service.py
- [X] T050 [US1] Implement document export and export status orchestration in mcp-platform/src/services/document_service.py
- [X] T051 [US1] Implement document audit logging for all document operations in mcp-platform/src/storage/audit_repository.py
- [X] T052 [US1] Register document MCP tools and schemas in mcp-platform/src/router/mcp_router.py
- [X] T053 [US1] Validate document errors map to standardized MCP responses in mcp-platform/src/core/errors.py

**Checkpoint**: User Story 1 is independently functional and can serve as MVP for dual-platform document operations.

---

## Phase 4: User Story 2 - 自动生成并归档办公报告 (Priority: P2)

**Goal**: 完成报告模板引擎开发，实现业务数据填充、自动排版、日报/周报/项目进度报告生成，并自动写入指定平台文档。

**Independent Test**: 提交合法业务数据、模板类型和目标平台，验证报告生成、任务状态、文档入库和错误处理均符合统一 MCP 响应。

### Tests for User Story 2

- [X] T054 [P] [US2] Add report tool contract tests for generate/get_task schemas in mcp-platform/tests/contract/test_report_robot_tools.py
- [X] T055 [P] [US2] Add template rendering unit tests in mcp-platform/tests/unit/test_template_engine.py
- [X] T056 [P] [US2] Add report service unit tests for valid and invalid data in mcp-platform/tests/unit/test_report_service.py
- [X] T057 [P] [US2] Add report generation integration tests in mcp-platform/tests/integration/test_report_integration.py

### Implementation for User Story 2

- [X] T058 [P] [US2] Implement manual data source adapter in mcp-platform/src/data_sources/manual_source.py
- [X] T059 [P] [US2] Implement local file data source adapter in mcp-platform/src/data_sources/local_file_source.py
- [X] T060 [P] [US2] Implement HTTP JSON data source adapter in mcp-platform/src/data_sources/http_api_source.py
- [X] T061 [P] [US2] Implement DingTalk form data source adapter in mcp-platform/src/data_sources/dingtalk_form_source.py
- [X] T062 [US2] Implement template rendering and null placeholder handling in mcp-platform/src/services/template_engine.py
- [X] T063 [US2] Implement asynchronous report generation workflow in mcp-platform/src/services/report_service.py
- [X] T064 [US2] Implement report task persistence and status transitions in mcp-platform/src/storage/task_repository.py
- [X] T065 [US2] Implement report progress SSE event broadcasting in mcp-platform/src/router/mcp_router.py
- [X] T066 [US2] Register report MCP tools and schemas in mcp-platform/src/router/mcp_router.py
- [X] T067 [US2] Ensure no report online editing endpoint or Tool is exposed in mcp-platform/src/router/mcp_router.py

**Checkpoint**: User Story 2 is independently functional and report outputs are generated and archived without online editing capability.

---

## Phase 5: User Story 3 - 通过企业机器人完成消息交互和指令调用 (Priority: P3)

**Goal**: 完成双平台机器人消息监听、消息解析、闲聊/指令分流、上下文会话、指令执行和主动消息推送逻辑开发。

**Independent Test**: 在 DingTalk 和 Feishu 机器人环境或 Mock 环境中发送闲聊、功能指令、多轮参数补充和推送请求，验证自动分流、上下文隔离和 MCP 调用链路。

### Tests for User Story 3

- [X] T068 [P] [US3] Add command parser unit tests for chat and function command routing in mcp-platform/tests/unit/test_command_parser.py
- [X] T069 [P] [US3] Add FSM state machine unit tests for collecting/confirming/executing flows in mcp-platform/tests/unit/test_state_machine.py
- [X] T070 [P] [US3] Add mixed-intent robot routing tests in mcp-platform/tests/unit/test_robot_intent_routing.py
- [X] T071 [P] [US3] Add robot integration tests for inbound messages and outbound pushes in mcp-platform/tests/integration/test_robot_integration.py
- [X] T072 [P] [US3] Add robot push performance test in mcp-platform/tests/performance/test_robot_push_perf.py

### Implementation for User Story 3

- [X] T073 [P] [US3] Implement command registry for shared dual-platform commands in mcp-platform/src/fsm/command_registry.py
- [X] T074 [US3] Implement command parser with function-command priority over casual chat in mcp-platform/src/services/command_parser.py
- [X] T075 [US3] Implement conversation FSM states and timeout transitions in mcp-platform/src/fsm/state_machine.py
- [X] T076 [US3] Implement optional LLM fallback guardrails in mcp-platform/src/fsm/llm_fallback.py
- [X] T077 [US3] Implement robot inbound handling and session isolation in mcp-platform/src/services/robot_service.py
- [X] T078 [US3] Implement robot conversation persistence queries in mcp-platform/src/storage/conversation_repository.py
- [X] T079 [US3] Implement DingTalk webhook parsing and verification in mcp-platform/src/adapters/dingtalk/webhook.py
- [X] T080 [US3] Implement Feishu webhook parsing and verification in mcp-platform/src/adapters/feishu/webhook.py
- [X] T081 [US3] Register robot send/broadcast/query_history MCP tools and schemas in mcp-platform/src/router/mcp_router.py
- [X] T082 [US3] Register webhook routes for both platforms in mcp-platform/src/router/webhook_router.py

**Checkpoint**: User Story 3 is independently functional and robot users can trigger document/report capabilities through chat commands.

---

## Phase 6: User Story 4 - 通过 Swagger 网页查看并调试接口 (Priority: P4)

**Goal**: 追加 Swagger 配套开发任务：引入 OpenAPI/Swagger 支撑、文档配置类、业务接口注解/元数据、Swagger UI 独立服务、网页在线调试链路和自动同步契约测试。

**Independent Test**: 启动核心 MCP 服务与文档服务，浏览器访问 `/swagger` 或 `/docs`，验证接口完整分类展示、参数/响应/错误码准确、Try it out 返回与 `/mcp/tools/call` 一致，且生产关闭和端口冲突行为正确。

### Tests for User Story 4

- [X] T083 [P] [US4] Add Swagger docs configuration unit tests in mcp-platform/tests/unit/test_swagger_docs_config.py
- [X] T084 [P] [US4] Add OpenAPI builder unit tests for runtime Tool aggregation in mcp-platform/tests/unit/test_openapi_builder.py
- [X] T085 [P] [US4] Add Swagger docs contract tests for OpenAPI paths and global error codes in mcp-platform/tests/contract/test_swagger_docs_contract.py
- [X] T086 [P] [US4] Add docs alignment contract tests for runtime Tool count and required fields in mcp-platform/tests/contract/test_mcp_api_docs_alignment.py
- [X] T087 [P] [US4] Add Swagger docs service integration tests for UI routes and disabled mode in mcp-platform/tests/integration/test_swagger_docs_service.py
- [X] T088 [P] [US4] Add Swagger Try it out proxy integration tests in mcp-platform/tests/integration/test_swagger_docs_service.py

### Implementation for User Story 4

- [X] T089 [P] [US4] Verify Swagger/OpenAPI dependencies are available via FastAPI and uvicorn in mcp-platform/pyproject.toml
- [X] T090 [US4] Add Swagger docs fields to GlobalSettings in mcp-platform/src/core/config.py
- [X] T091 [US4] Add Swagger docs configuration examples in mcp-platform/config/config.yaml.example
- [X] T092 [P] [US4] Add code-owned MCP Tool documentation metadata in mcp-platform/src/docs/metadata.py
- [X] T093 [US4] Add global error code metadata export in mcp-platform/src/core/errors.py
- [X] T094 [US4] Implement OpenAPI document generation from runtime TOOLS in mcp-platform/src/docs/openapi_builder.py
- [X] T095 [US4] Implement Swagger UI route registration and static UI helpers in mcp-platform/src/docs/ui.py
- [X] T096 [US4] Implement Try it out proxy to standard MCP tools/call in mcp-platform/src/docs/proxy.py
- [X] T097 [US4] Implement independent Swagger docs FastAPI app factory in mcp-platform/src/docs/app.py
- [X] T098 [US4] Bind optional docs server startup and graceful shutdown in mcp-platform/src/main.py
- [X] T099 [US4] Implement docs port conflict logging and non-fatal degradation in mcp-platform/src/main.py
- [X] T100 [US4] Ensure Swagger UI groups document/report/robot/MCP operations in mcp-platform/src/docs/openapi_builder.py
- [X] T101 [US4] Ensure Swagger schemas include parameter type, required flag, default value, response schema, examples, and global errors in mcp-platform/src/docs/openapi_builder.py
- [X] T102 [US4] Ensure Swagger online debug requests preserve auth, trace_id, permissions, and audit behavior in mcp-platform/src/docs/proxy.py
- [X] T103 [US4] Update human-readable API documentation for Swagger online docs in mcp-platform/docs/mcp-api.md
- [X] T104 [US4] Update machine-readable Swagger docs contract snapshot in specs/002-dual-platform-mcp-swagger/contracts/swagger-docs.openapi.json
- [X] T105 [US4] Update global error code contract snapshot in specs/002-dual-platform-mcp-swagger/contracts/error-codes.json

**Checkpoint**: User Story 4 is independently functional and Swagger remains an auxiliary docs/debug capability without changing core MCP execution.

---

## Phase 7: Cross-Story MCP Service Entry and System Integration

**Purpose**: 封装统一标准 MCP 服务入口，注册全部业务调用工具，并进行全项目单元自测、双平台联调测试。

- [X] T106 Register all document/report/robot MCP tools in a single runtime registry in mcp-platform/src/router/mcp_router.py
- [X] T107 Validate MCP tools/list response includes all business tools and schemas in mcp-platform/tests/contract/test_mcp_api_docs_alignment.py
- [X] T108 Validate MCP tools/call dispatch covers all registered tools in mcp-platform/tests/contract/test_report_robot_tools.py
- [X] T109 Validate SSE event stream remains available for reports and service shutdown in mcp-platform/tests/integration/test_sse_events.py
- [X] T110 Validate internal cleanup and health routes remain available in mcp-platform/src/router/internal_router.py
- [X] T111 [P] Run all unit tests and record command in specs/002-dual-platform-mcp-swagger/quickstart.md
- [X] T112 [P] Run all contract tests and record command in specs/002-dual-platform-mcp-swagger/quickstart.md
- [X] T113 [P] Run dual-platform integration tests and record command in specs/002-dual-platform-mcp-swagger/quickstart.md
- [X] T114 [P] Run ruff lint validation and record command in specs/002-dual-platform-mcp-swagger/quickstart.md
- [X] T115 Run service smoke startup validation for core MCP and Swagger docs in specs/002-dual-platform-mcp-swagger/quickstart.md

---

## Phase 8: Polish & Documentation

**Purpose**: 编写项目部署文档、MCP 调用示例、接口对接使用说明，并完成上线验收清单对齐。

- [X] T116 [P] Update MCP platform README with setup, dual-platform configuration, and Swagger docs usage in mcp-platform/README.md
- [X] T117 [P] Update deployment instructions for local, resident, and container modes in mcp-platform/README.md
- [X] T118 [P] Update MCP invocation examples for document/report/robot tools in mcp-platform/docs/mcp-api.md
- [X] T119 [P] Add or update report generation usage example in mcp-platform/examples/report_generation.py
- [X] T120 [P] Update acceptance checklist statuses or findings in specs/002-dual-platform-mcp-swagger/checklists/acceptance.md
- [X] T121 [P] Update requirements checklist statuses or findings in specs/002-dual-platform-mcp-swagger/checklists/requirements.md
- [X] T122 Validate quickstart end-to-end instructions in specs/002-dual-platform-mcp-swagger/quickstart.md
- [X] T123 Verify no new Swagger persistence migration is required in mcp-platform/src/storage/database.py
- [X] T124 Verify production Swagger disabled behavior is documented in mcp-platform/config/config.yaml.example
- [X] T125 Validate risk mitigation coverage and update specs/002-dual-platform-mcp-swagger/risk-analysis.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 Setup**: No dependencies; can start immediately.
- **Phase 2 Foundational**: Depends on Setup; blocks all user stories.
- **Phase 3 User Story 1**: Depends on Foundational; MVP for core document operations.
- **Phase 4 User Story 2**: Depends on Foundational and uses document storage behavior from US1 for report output.
- **Phase 5 User Story 3**: Depends on Foundational and calls MCP capabilities from US1/US2 through command flow.
- **Phase 6 User Story 4**: Depends on Foundational and runtime MCP Tool registry; can be implemented after core tool schemas are stable.
- **Phase 7 Integration**: Depends on desired user stories being complete.
- **Phase 8 Polish**: Depends on integration validation.

### Original Core Task Order Preservation

1. Project foundation and global configuration: T001-T012
2. Dual-platform abstractions: T013-T016
3. DingTalk SDK/auth encapsulation: T017-T021
4. Feishu SDK/auth encapsulation: T022-T026
5. Dual-platform document business logic: T041-T053
6. Report template engine and generation: T054-T067
7. Robot listening/parsing/command execution: T068-T082
8. Unified MCP service entry and tool registration: T106-T110
9. Swagger docs companion development: T083-T105
10. Full unit and dual-platform integration testing: T111-T115
11. Deployment docs, MCP examples, interface usage docs, and risk plan: T116-T125

### User Story Dependencies

- **US1 (P1)**: Start after Phase 2; no dependency on other user stories.
- **US2 (P2)**: Start after Phase 2; integrates with document write/archive behavior from US1 for final storage.
- **US3 (P3)**: Start after Phase 2; invokes existing MCP capabilities and should not bypass MCP router.
- **US4 (P4)**: Start after Phase 2; best after runtime Tool schemas exist so OpenAPI generation has stable source data.

### Within Each User Story

- Tests are listed before implementation and should fail before code is added.
- Models/config before services.
- Services before routers/endpoints.
- Runtime Tool schema before docs OpenAPI snapshot.
- Story checkpoint must pass before moving to dependent integration tasks.

## Parallel Opportunities

- Setup verification tasks T002-T008 can run in parallel.
- Foundational platform adapter tasks T018-T026 can run in parallel after config and ports are understood.
- US1 tests T041-T044 can run in parallel before document implementation.
- US2 data source tasks T058-T061 can run in parallel.
- US3 tests T068-T072 can run in parallel.
- US4 tests T083-T088 can run in parallel.
- Documentation updates T116-T121 can run in parallel after implementation stabilizes.

## Parallel Example: User Story 4

```text
Task: T083 [P] [US4] Add Swagger docs configuration unit tests in mcp-platform/tests/unit/test_swagger_docs_config.py
Task: T084 [P] [US4] Add OpenAPI builder unit tests for runtime Tool aggregation in mcp-platform/tests/unit/test_openapi_builder.py
Task: T085 [P] [US4] Add Swagger docs contract tests for OpenAPI paths and global error codes in mcp-platform/tests/contract/test_swagger_docs_contract.py
Task: T087 [P] [US4] Add Swagger docs service integration tests for UI routes and disabled mode in mcp-platform/tests/integration/test_swagger_docs_service.py
```

## Parallel Example: Documentation Phase

```text
Task: T116 [P] Update MCP platform README with setup, dual-platform configuration, and Swagger docs usage in mcp-platform/README.md
Task: T118 [P] Update MCP invocation examples for document/report/robot tools in mcp-platform/docs/mcp-api.md
Task: T119 [P] Add or update report generation usage example in mcp-platform/examples/report_generation.py
Task: T120 [P] Update acceptance checklist statuses or findings in specs/002-dual-platform-mcp-swagger/checklists/acceptance.md
Task: T125 Validate risk mitigation coverage and update specs/002-dual-platform-mcp-swagger/risk-analysis.md
```

## Implementation Strategy

### MVP First: User Story 1 Only

1. Complete Phase 1 Setup.
2. Complete Phase 2 Foundational.
3. Complete Phase 3 User Story 1 document operations.
4. Stop and validate document creation/edit/move/permission/export across DingTalk and Feishu.
5. Demonstrate MVP through `/mcp/tools/list` and `/mcp/tools/call`.

### Incremental Delivery

1. Deliver US1 document operations first.
2. Add US2 report generation and automatic document archive.
3. Add US3 robot chat/command/push flow through MCP tools.
4. Add US4 Swagger docs and Try it out after runtime Tool schemas are stable.
5. Complete Phase 7 and Phase 8 for full release readiness.

### Parallel Team Strategy

1. One developer owns foundational config/errors/storage.
2. One developer owns DingTalk adapter tasks.
3. One developer owns Feishu adapter tasks.
4. Story teams can then split across document, report, robot, and Swagger phases using [P] tasks as safe parallel slices.

## Notes

- `[P]` tasks modify different files or can be done independently after their phase prerequisites.
- `[US1]` maps to dual-platform document operations.
- `[US2]` maps to report generation and archive.
- `[US3]` maps to robot interaction and command execution.
- `[US4]` maps to Swagger online documentation and web debugging.
- Every task includes an exact file path for LLM execution.
- Tests are intentionally included because the user requested full self-test and dual-platform integration validation.
