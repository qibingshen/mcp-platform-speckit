# Tasks: 通用化 AI 工具 MCP 接入适配

**Input**: Design documents from `/specs/005-ai-tool-mcp-adapter/`  
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: 已明确要求“多工具单测、混合并发调用联调测试”，并且规格包含专项验收项；因此本任务清单包含 contract/unit/integration/concurrency/compatibility 测试任务。

**Organization**: 任务按用户故事组织，保持原有业务、测试、运维、推送相关开发顺序与内容不变；新增通用 AI 工具适配开发任务仅包裹现有 MCP 入口和业务分发链路。

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 初始化通用 AI 工具适配开发所需目录、配置模板、工具分类文档和测试骨架。

- [X] T001 Create AI gateway package scaffolding in `mcp-platform/src/services/ai_gateway/__init__.py`
- [X] T002 [P] Create AI gateway schema module placeholder in `mcp-platform/src/schemas/ai_gateway.py`
- [X] T003 [P] Create AI client ORM module placeholder in `mcp-platform/src/models/ai_client.py`
- [X] T004 [P] Create AI client repository placeholder in `mcp-platform/src/storage/ai_client_repository.py`
- [X] T005 [P] Add runtime AI client config template in `mcp-platform/config/ai-clients.example.yaml` from `specs/005-ai-tool-mcp-adapter/contracts/ai-client-config-template.yaml`
- [X] T006 [P] Document mainstream AI development tool taxonomy and protocol categories in `specs/005-ai-tool-mcp-adapter/client-taxonomy.md`
- [X] T007 [P] Create contract test file for MCP gateway endpoints in `mcp-platform/tests/contract/test_ai_gateway_contract.py`
- [X] T008 [P] Create integration test file for AI gateway flow in `mcp-platform/tests/integration/test_ai_gateway_flow.py`
- [X] T009 [P] Create unit test file for protocol adapter rules in `mcp-platform/tests/unit/test_ai_protocol_adapter.py`
- [X] T010 [P] Create unit test file for policy and rate limiting in `mcp-platform/tests/unit/test_ai_policy_engine.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 建立所有用户故事共用的数据结构、配置加载、能力目录、错误模型和测试工具。完成前不进入用户故事实现。

**CRITICAL**: No user story work can begin until this phase is complete.

- [X] T011 [P] Add failing schema tests for AIClientProfile, ProtocolAdapterRule, ClientAccessPolicy, AIClientSession, and AIClientInvocationRecord in `mcp-platform/tests/unit/test_ai_gateway_schemas.py`
- [X] T012 Implement Pydantic schemas for AIClientProfile, ProtocolAdapterRule, ClientAccessPolicy, CapabilityExposure, AIClientSession, AIClientInvocationRecord, and ClientUsageAggregate in `mcp-platform/src/schemas/ai_gateway.py`
- [X] T013 [P] Add failing ORM model tests for AI client sessions, invocation records, and usage aggregates in `mcp-platform/tests/unit/test_ai_invocation_repository.py`
- [X] T014 Implement SQLAlchemy ORM models for AI client sessions, invocation records, and usage aggregates in `mcp-platform/src/models/ai_client.py`
- [X] T015 [P] Add failing repository tests for append-only invocation records and statistics queries in `mcp-platform/tests/unit/test_ai_invocation_repository.py`
- [X] T016 Implement AIClientRepository append, query_invocations, and query_statistics methods in `mcp-platform/src/storage/ai_client_repository.py`
- [X] T017 [P] Add failing config-loading tests for `config/ai-clients.example.yaml` and env interpolation in `mcp-platform/tests/unit/test_ai_gateway_config.py`
- [X] T018 Extend AppConfig with AI gateway config loading and validation in `mcp-platform/src/core/config.py`
- [X] T019 [P] Add failing capability catalog tests for existing document, report, robot, test, delivery, swagger, and cli capability groups in `mcp-platform/tests/unit/test_ai_capability_catalog.py`
- [X] T020 Implement capability exposure catalog that maps existing MCP TOOLS into capability groups in `mcp-platform/src/services/ai_gateway/capability_catalog.py`
- [X] T021 [P] Add shared AI gateway error-code tests for client_not_allowed, permission_denied, rate_limited, protocol_version_unsupported, adapter_rule_not_found, invalid_arguments, and tool_not_found in `mcp-platform/tests/unit/test_ai_gateway_errors.py`
- [X] T022 Implement unified AI gateway errors and sanitized error payload helpers in `mcp-platform/src/services/ai_gateway/errors.py`
- [X] T023 [P] Add AI gateway pytest fixtures for client profiles, adapter rules, access policies, and fake dispatch results in `mcp-platform/tests/fixtures/ai_gateway.py`
- [X] T024 Import AI gateway pytest fixtures from `mcp-platform/tests/conftest.py`

**Checkpoint**: Foundation ready; user story implementation can now begin.

---

## Phase 3: User Story 1 - 外部 AI 工具统一调用全部业务能力 (Priority: P1) MVP

**Goal**: 外部 AI 客户端作为标准 MCP 客户端连接服务，发现全部已开放能力，并通过网关转发到现有业务分发链路。

**Independent Test**: 使用标准 MCP 模拟客户端完成 `/mcp/initialize`、`/mcp/tools/list`、`/mcp/tools/call`，验证文档、报告、机器人、自动化测试代表性能力可被发现和调用，且原 `_dispatch` 业务结果不变。

### Tests for User Story 1


### Implementation for User Story 1

- [X] T025 [P] [US1] Add contract test for `POST /mcp/initialize` successful handshake in `mcp-platform/tests/contract/test_ai_gateway_contract.py`
- [X] T026 [P] [US1] Add contract test for permission-filtered `POST /mcp/tools/list` with capability metadata in `mcp-platform/tests/contract/test_ai_gateway_contract.py`
- [X] T027 [P] [US1] Add contract test for `POST /mcp/tools/call` returning result, traceId, and client summary in `mcp-platform/tests/contract/test_ai_gateway_contract.py`
- [X] T028 [P] [US1] Add integration test for calling document, report, robot, and test representative tools through AI gateway in `mcp-platform/tests/integration/test_ai_gateway_flow.py`
- [X] T029 [P] [US1] Add regression test proving existing `/mcp/tools/list` and `/mcp/tools/call` behavior remains compatible for legacy callers in `mcp-platform/tests/integration/test_ai_gateway_flow.py`
- [X] T030 [US1] Implement AI gateway orchestration skeleton with initialize, list_tools, and call_tool methods in `mcp-platform/src/services/ai_gateway/gateway.py`
- [X] T031 [US1] Implement client context extraction from headers, body, and connection metadata in `mcp-platform/src/services/ai_gateway/client_identifier.py`
- [X] T032 [US1] Implement MCP initialize response builder and session creation in `mcp-platform/src/services/ai_gateway/gateway.py`
- [X] T033 [US1] Add `POST /mcp/initialize` route wired to AI gateway in `mcp-platform/src/router/mcp_router.py`
- [X] T034 [US1] Wrap existing `list_tools` route with AI gateway capability filtering while preserving existing response compatibility in `mcp-platform/src/router/mcp_router.py`
- [X] T035 [US1] Wrap existing `call_tool` route with AI gateway pre-processing and post-processing while preserving `_dispatch` as the only business execution path in `mcp-platform/src/router/mcp_router.py`
- [X] T036 [US1] Add AI gateway service construction to application container setup in `mcp-platform/src/main.py`
- [X] T037 [US1] Extend container to expose AI gateway service without changing document, report, robot, or test service contracts in `mcp-platform/src/container.py`
- [X] T038 [US1] Ensure tool response payload includes traceId and client summary for AI gateway calls in `mcp-platform/src/services/ai_gateway/gateway.py`

**Checkpoint**: User Story 1 should be independently functional and demoable as the MVP.

---

## Phase 4: User Story 2 - 不同客户端协议差异被统一抹平 (Priority: P2)

**Goal**: 建立差异化协议适配规则库，支持按工具系列、协议类型、鉴权方式、数据编解码格式完成请求解析和响应封装。

**Independent Test**: 使用 IDE 助手、本地 CLI、桌面客户端、网页端和自动化 Agent 五类模拟客户端，以不同 Header/body/版本/字段别名调用同一业务能力，验证内部业务调用语义和结果一致。

### Tests for User Story 2

- [X] T039 [P] [US2] Add protocol matching tests for IDE assistant, local CLI, desktop app, web agent, automation agent, and unknown client categories in `mcp-platform/tests/unit/test_ai_protocol_adapter.py`
- [X] T040 [P] [US2] Add request decoder tests for standard MCP JSON, header-auth JSON, signed-header JSON, and anonymous-limited JSON variants in `mcp-platform/tests/unit/test_ai_protocol_adapter.py`
- [X] T041 [P] [US2] Add parameter mapping tests for field aliases and nested `arguments` extraction in `mcp-platform/tests/unit/test_ai_protocol_adapter.py`
- [X] T042 [P] [US2] Add response wrapper tests for old and current protocol response shapes in `mcp-platform/tests/unit/test_ai_protocol_adapter.py`
- [X] T043 [P] [US2] Add integration test proving three protocol variants produce identical business result for the same tool call in `mcp-platform/tests/integration/test_ai_gateway_flow.py`

### Implementation for User Story 2

- [X] T044 [P] [US2] Finalize mainstream AI tool taxonomy with protocol type, interaction feature, auth mode, and payload format rows in `specs/005-ai-tool-mcp-adapter/client-taxonomy.md`
- [X] T045 [US2] Implement ProtocolAdapterRule matcher for client type, tool family, headers, body fields, and protocol version in `mcp-platform/src/services/ai_gateway/protocol_adapter.py`
- [X] T046 [US2] Implement request decoding for JSON body, nested argument paths, header auth extractors, and client metadata extractors in `mcp-platform/src/services/ai_gateway/protocol_adapter.py`
- [X] T047 [US2] Implement parameter alias mapping and passthrough validation in `mcp-platform/src/services/ai_gateway/protocol_adapter.py`
- [X] T048 [US2] Implement response formatter for traceId, client summary, result path, and compatibility wrappers in `mcp-platform/src/services/ai_gateway/response_formatter.py`
- [X] T049 [US2] Implement version compatibility policy evaluation and unsupported-version errors in `mcp-platform/src/services/ai_gateway/protocol_adapter.py`
- [X] T050 [US2] Add default adapter rules for standard MCP JSON, token-header clients, signed-header clients, web-agent clients, and unknown limited clients in `mcp-platform/config/ai-clients.example.yaml`
- [X] T051 [US2] Load adapter rules from runtime config into AI gateway startup wiring in `mcp-platform/src/main.py`
- [X] T052 [US2] Ensure protocol adapter never calls document, report, robot, or test service directly in `mcp-platform/src/services/ai_gateway/protocol_adapter.py`

**Checkpoint**: User Story 2 should support multi-category client formats without changing core business behavior.

---

## Phase 5: User Story 3 - 精细化接入管控与调用审计 (Priority: P3)

**Goal**: 支持黑白名单、权限分组、调用限流、来源识别、分类日志和运维统计查询。

**Independent Test**: 配置不同客户端和工具类别的 allowlist/denylist/ability group/rate limit，验证授权成功、越权拒绝、超频限流，并能按客户端类型查询日志和统计。

### Tests for User Story 3

- [X] T053 [P] [US3] Add policy engine tests for allowlist, denylist, client type policy, client ID policy, capability group allow, and denied capability override in `mcp-platform/tests/unit/test_ai_policy_engine.py`
- [X] T054 [P] [US3] Add side-effect protection tests for robot.send, robot.broadcast, document.create, test.run, and test.deliver_report in `mcp-platform/tests/unit/test_ai_policy_engine.py`
- [X] T055 [P] [US3] Add rate limiter tests for per-client, per-client-type, per-capability, and high-risk capability windows in `mcp-platform/tests/unit/test_ai_policy_engine.py`
- [X] T056 [P] [US3] Add repository tests for querying invocation records by client_type, client_id, capability_group, status, and time range in `mcp-platform/tests/unit/test_ai_invocation_repository.py`
- [X] T057 [P] [US3] Add contract tests for `/internal/ai-clients/invocations`, `/internal/ai-clients/statistics`, and `/internal/ai-clients/policies/evaluate` in `mcp-platform/tests/contract/test_ai_gateway_contract.py`
- [X] T058 [P] [US3] Add integration test proving rejected, rate_limited, failed, and succeeded calls all write classified invocation records in `mcp-platform/tests/integration/test_ai_gateway_flow.py`

### Implementation for User Story 3

- [X] T059 [US3] Implement policy evaluation for client allowlist, denylist, client type, client ID, capability group, denied capability, and side-effect protection in `mcp-platform/src/services/ai_gateway/policy_engine.py`
- [X] T060 [US3] Implement in-memory async rate limiter with configurable time windows in `mcp-platform/src/services/ai_gateway/rate_limiter.py`
- [X] T061 [US3] Wire policy and rate limit checks into AI gateway before `_dispatch` execution in `mcp-platform/src/services/ai_gateway/gateway.py`
- [X] T062 [US3] Persist AI invocation records for accepted, rejected, rate_limited, failed, and succeeded calls in `mcp-platform/src/services/ai_gateway/gateway.py`
- [X] T063 [US3] Add internal AI invocation query and statistics endpoints in `mcp-platform/src/router/internal_router.py`
- [X] T064 [US3] Add policy evaluation endpoint for admin diagnostics in `mcp-platform/src/router/internal_router.py`
- [X] T065 [US3] Implement internal operation query endpoints for invocation logs, statistics, and policy evaluation in `mcp-platform/src/router/internal_router.py`
- [X] T066 [US3] Register AI client internal routes with existing FastAPI app without exposing them to external AI clients in `mcp-platform/src/main.py`
- [X] T067 [US3] Add default access policies for IDE standard, local CLI, web agent, automation agent, and unknown minimal profiles in `mcp-platform/config/ai-clients.example.yaml`

**Checkpoint**: User Story 3 should allow administrators to govern and audit AI tool access independently.

---

## Phase 6: User Story 4 - 多连接环境、并发调度、版本兼容与快速扩展 (Priority: P4)

**Goal**: 支持 IDE、本地、网页端和自动化工具的连接环境分类；稳定处理多类客户端并发调用；兼容新旧协议版本；提供新增同类工具的快速接入规范。

**Independent Test**: 使用多类模拟客户端并发执行连接、能力发现和工具调用，验证无阻塞、无未处理异常、连接计数正确释放；同时验证旧版本客户端可降级交互，新工具可按模板快速接入。

### Tests for User Story 4

- [X] T068 [P] [US4] Add connection manager tests for global, per-client-type, per-client, and SSE connection limits in `mcp-platform/tests/unit/test_ai_connection_manager.py`
- [X] T069 [P] [US4] Add concurrency integration test for mixed IDE, local CLI, web agent, desktop app, and automation agent calls in `mcp-platform/tests/integration/test_ai_gateway_concurrency.py`
- [X] T070 [P] [US4] Add protocol compatibility tests for current version, old version downgrade, unknown new fields, and unsupported minimum version in `mcp-platform/tests/unit/test_ai_protocol_adapter.py`
- [X] T071 [P] [US4] Add quick onboarding test that loads a new same-category AI tool profile only from YAML config in `mcp-platform/tests/integration/test_ai_gateway_flow.py`
- [X] T072 [P] [US4] Add SSE connection governance integration test for `/mcp/events` client classification and cleanup in `mcp-platform/tests/integration/test_ai_gateway_concurrency.py`

### Implementation for User Story 4

- [X] T073 [US4] Implement connection manager with global, client type, client ID, and connection mode counters in `mcp-platform/src/services/ai_gateway/connection_manager.py`
- [X] T074 [US4] Integrate connection manager with `POST /mcp/initialize`, `POST /mcp/tools/call`, and `GET /mcp/events` in `mcp-platform/src/router/mcp_router.py`
- [X] T075 [US4] Add connection release and cleanup handling for disconnects, rejected sessions, and server shutdown in `mcp-platform/src/services/ai_gateway/connection_manager.py`
- [X] T076 [US4] Implement backpressure responses for connection capacity exhaustion and high-risk capability saturation in `mcp-platform/src/services/ai_gateway/gateway.py`
- [X] T077 [US4] Add version policy defaults for current, deprecated, and unsupported protocol versions in `mcp-platform/config/ai-clients.example.yaml`
- [X] T078 [US4] Ensure old-version capability discovery hides unsupported metadata while preserving tool name, description, and inputSchema in `mcp-platform/src/services/ai_gateway/capability_catalog.py`
- [X] T079 [US4] Add same-category tool onboarding helper validation for new profiles and adapter rules in `mcp-platform/src/services/ai_gateway/config_loader.py`
- [X] T080 [US4] Document quick onboarding flow for new AI tools in `mcp-platform/docs/ai-client-onboarding.md`

**Checkpoint**: User Story 4 should make multi-client concurrency, protocol compatibility, and future tool onboarding independently testable.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: 补齐文档、配置示例、专项验收、回归验证、中文文档规范和质量检查。

- [X] T081 [P] Add user-facing AI client connection examples for IDE assistant, local CLI, desktop app, web agent, and automation agent in `mcp-platform/docs/ai-client-connection-examples.md`
- [X] T082 [P] Update quickstart validation commands and expected outputs in `specs/005-ai-tool-mcp-adapter/quickstart.md`
- [X] T083 [P] Update `.env.example` with AI gateway config path, client auth token placeholder, and rate-limit notes in `mcp-platform/.env.example`
- [X] T084 [P] Update project README with universal AI client adapter overview and links to onboarding docs in `mcp-platform/README.md`
- [X] T085 Add full专项验收 checklist mapping AIA-001 through AIA-008 to test commands in `specs/005-ai-tool-mcp-adapter/acceptance-checklist.md`
- [X] T086 Run AI gateway unit tests with `..\.venv\Scripts\python.exe -m pytest tests/unit/test_ai_gateway_schemas.py tests/unit/test_ai_protocol_adapter.py tests/unit/test_ai_policy_engine.py tests/unit/test_ai_connection_manager.py tests/unit/test_ai_invocation_repository.py` from `mcp-platform/`
- [X] T087 Run AI gateway contract and integration tests with `..\.venv\Scripts\python.exe -m pytest tests/contract/test_ai_gateway_contract.py tests/integration/test_ai_gateway_flow.py tests/integration/test_ai_gateway_concurrency.py` from `mcp-platform/`
- [X] T088 Run existing regression tests with `..\.venv\Scripts\python.exe -m pytest tests` from `mcp-platform/`
- [X] T089 Run lint check with `..\.venv\Scripts\python.exe -m ruff check src tests` from `mcp-platform/`
- [X] T090 Verify generated documentation and added comments/docstrings use Chinese while preserving protocol fields, commands, paths, and code identifiers in `mcp-platform/docs/ai-client-onboarding.md`
- [X] T091 Verify original business, testing, operations, and push behavior remains unchanged by reviewing regression results in `specs/005-ai-tool-mcp-adapter/acceptance-checklist.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 Setup**: No dependencies; can start immediately.
- **Phase 2 Foundational**: Depends on Phase 1; blocks all user stories.
- **Phase 3 US1**: Depends on Phase 2; MVP and required before full protocol/policy integration.
- **Phase 4 US2**: Depends on Phase 2; can run after US1 gateway skeleton exists for integration tests.
- **Phase 5 US3**: Depends on Phase 2; integrates with US1 gateway path and can run alongside US2 after gateway skeleton is stable.
- **Phase 6 US4**: Depends on US1 gateway path plus US2 version policy and US3 rate-limit primitives.
- **Phase 7 Polish**: Depends on desired user stories being complete.

### User Story Dependencies

- **US1 (P1)**: Independent MVP after Foundational; exposes standard MCP server connection, discovery, and call path.
- **US2 (P2)**: Can be implemented after Foundational and US1 skeleton; protocol adapter remains independently testable through unit tests.
- **US3 (P3)**: Can be implemented after Foundational and US1 skeleton; policy/rate/audit modules remain independently testable through unit tests.
- **US4 (P4)**: Depends on gateway, adapter, and governance primitives; validates concurrency, compatibility, and fast onboarding.

### Within Each User Story

- Contract/unit/integration tests are written before implementation.
- Schemas and models precede services.
- Services precede router wiring.
- Router wiring precedes end-to-end integration validation.
- Each checkpoint must pass independently before relying on that story in later phases.

## Parallel Opportunities

- Setup placeholders T002-T010 can run in parallel because they touch different files.
- Foundational tests T011, T013, T015, T017, T019, T021, T023 can run in parallel before implementation.
- US2 protocol tests T039-T043 can run in parallel with US3 policy/audit tests T053-T058 after Phase 2.
- US4 concurrency and compatibility tests T068-T072 can run in parallel once gateway skeleton exists.
- Documentation tasks T081-T084 can run in parallel after implementation paths stabilize.

## Parallel Example: User Story 2

```bash
# Independent test/spec tasks for protocol adaptation
Task: "T039 [P] [US2] Add protocol matching tests in mcp-platform/tests/unit/test_ai_protocol_adapter.py"
Task: "T040 [P] [US2] Add request decoder tests in mcp-platform/tests/unit/test_ai_protocol_adapter.py"
Task: "T041 [P] [US2] Add parameter mapping tests in mcp-platform/tests/unit/test_ai_protocol_adapter.py"
Task: "T042 [P] [US2] Add response wrapper tests in mcp-platform/tests/unit/test_ai_protocol_adapter.py"
Task: "T044 [P] [US2] Finalize mainstream AI tool taxonomy in specs/005-ai-tool-mcp-adapter/client-taxonomy.md"
```

## Parallel Example: User Story 3

```bash
# Independent governance and observability tests
Task: "T053 [P] [US3] Add policy engine tests in mcp-platform/tests/unit/test_ai_policy_engine.py"
Task: "T055 [P] [US3] Add rate limiter tests in mcp-platform/tests/unit/test_ai_policy_engine.py"
Task: "T056 [P] [US3] Add repository query tests in mcp-platform/tests/unit/test_ai_invocation_repository.py"
Task: "T057 [P] [US3] Add operations contract tests in mcp-platform/tests/contract/test_ai_gateway_contract.py"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 Setup.
2. Complete Phase 2 Foundational.
3. Complete Phase 3 User Story 1.
4. Validate `/mcp/initialize`, `/mcp/tools/list`, `/mcp/tools/call` through gateway with one standard MCP client profile.
5. Confirm existing MCP callers still work.

### Incremental Delivery

1. Setup + Foundational establishes schemas, config, models, repository, errors, and capability catalog.
2. US1 delivers standard MCP server gateway and business call pass-through.
3. US2 adds all-category protocol adaptation and format normalization.
4. US3 adds black/white list, permission groups, rate limits, classified logs, and operational statistics.
5. US4 adds concurrency governance, version compatibility, and fast onboarding path.
6. Polish validates AIA-001 through AIA-008 and full original regression suite.

### Coverage Map For User-Requested Added Tasks

- 市面主流 AI 开发工具调研归类: T006, T044
- 通用 MCP 适配网关基础框架与统一抽象: T030-T038
- 分品类协议、格式、鉴权适配开发: T039-T052
- 黑白名单、权限分组、调用限流: T053-T061, T067
- 日志统计客户端类型识别与分类记录: T056-T058, T062-T066
- 多工具单测、混合并发调用联调测试: T039-T043, T053-T058, T068-T072, T086-T087
- 通用接入文档和连接配置示例: T005, T080-T085

### Coverage Map For Added Tool-Adaptation Risks

- 协议持续迭代更新风险: T049, T070, T077, T078
- 大量客户端并发资源挤占风险: T068, T069, T073-T076
- 数据格式差异解析异常风险: T040-T043, T046-T048, T021-T022
- 未知非法客户端恶意接入风险: T031, T053, T059, T067
- 工具功能调用权限越界风险: T053-T055, T059-T061

## Notes

- `[P]` tasks touch different files or independent test cases and can run in parallel.
- `[US1]` through `[US4]` labels map directly to the user stories in `spec.md`.
- Setup and Foundational tasks intentionally have no story label per Spec Kit rules.
- Polish tasks intentionally have no story label per Spec Kit rules.
- All task descriptions include exact file paths or exact validation command locations.
