# Implementation Plan: 智能测试中心

**Branch**: `005-smart-test-center` | **Date**: 2026-05-21 | **Spec**: [spec.md](./spec.md)  
**Input**: Feature specification from `/specs/004-smart-test-center/spec.md`

## Summary

在原有架构完全不变、原有双平台文档操作、办公报告、机器人对话、Swagger 在线文档服务和 CLI 命令行工具保持兼容的前提下，新增独立的统一可配置智能测试中心。该能力作为附属辅助模块接入现有 FastAPI/MCP/CLI 体系，提供 Swagger 接口自动化测试、接口性能测试、页面自动化测试、统一 AI 分析报告、群推送、在线文档归档、历史记录、任务状态管理和定时批量测试。

技术策略是新增 `test` 能力域：`TestService` 负责任务编排和状态机，三个测试引擎分别处理 Swagger/API、性能、页面自动化；`LLMService` 统一大模型调度；`TestReportService` 统一生成报告；MCP Tool、CLI 命令和 HTTP 路由均调用同一服务层；报告投递通过现有 `RobotService` 和 `DocumentService` 复用钉钉/飞书能力。

## Technical Context

**Language/Version**: Python 3.11+  
**Primary Dependencies**: FastAPI、Pydantic v2、SQLAlchemy async、Alembic、httpx、PyYAML、APScheduler、structlog、Jinja2、钉钉官方 SDK、飞书 `lark-oapi`；新增页面自动化建议使用 Python Playwright；大模型调用优先采用通用 OpenAI-compatible HTTP JSON 接口。  
**Storage**: 继续使用现有 SQLite/PostgreSQL + SQLAlchemy async + Alembic；新增测试任务、测试结果、AI 分析日志、报告、投递记录、定时计划等专用表。  
**Testing**: `pytest`、`pytest-asyncio`、`respx`、FastAPI 测试客户端、CLI 契约测试、MCP/API 对齐测试、性能指标单元测试、页面自动化引擎适配层可使用 mock browser/session。  
**Target Platform**: 本地调试、容器部署、服务常驻部署均保持兼容；HTTP 服务继续运行在 FastAPI 应用内，Swagger 在线文档服务保持独立可选启动。  
**Project Type**: Python Web Service + MCP HTTP/SSE + CLI 工具 + 后台异步任务。  
**Performance Goals**: 测试任务创建接口 P95 ≤ 500ms；任务状态查询 P95 ≤ 300ms；报告生成在测试完成后 2 分钟内完成；性能测试指标必须可追溯到原始样本。  
**Constraints**: 不修改项目宪法；不改变原有文档/报告/机器人/Swagger/CLI 行为；测试中心不得阻塞现有业务请求；敏感凭据不落明文；生产环境破坏性接口默认跳过或显式确认。  
**Scale/Scope**: 支持单任务解析数百级接口、性能测试可配置并发和请求总量、页面自动化保存步骤级截图/日志；历史查询常规 3 秒内返回。

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

依据《钉钉MCP中控服务 Constitution v1.1.0》逐项核查：

- [x] **原则 I — MCP 协议标准化**：新增 `test.run`、`test.get_task`、`test.control`、`test.list_reports`、`test.deliver_report` 必须包含 `name` / `description` / `inputSchema`，契约见 [contracts/mcp-tools.yaml](./contracts/mcp-tools.yaml)；入参与出参继续走 JSON Schema/Pydantic 校验。
- [x] **原则 II — 钉钉官方 SDK 优先**：测试中心不直接调用钉钉底层 API；报告推送和文档归档复用现有 `RobotService` / `DocumentService`，继续由钉钉官方 SDK adapter 承担平台访问。
- [x] **原则 III — 能力边界清晰分层**：新增独立 `test` 辅助能力域，不侵入 `doc_*`、`report_*`、`robot_*`；跨域仅通过服务层接口调用文档/机器人能力。
- [x] **原则 IV — 可观测性与操作留痕**：测试任务创建、状态变化、暂停、终止、重测、报告投递均写结构化日志和测试审计事件；`trace_id` 贯穿 MCP/CLI/HTTP 入口。
- [x] **原则 V — 配置驱动多租户隔离**：大模型、推送目标、文档归档、测试环境和平台企业配置均走配置或请求参数；不硬编码 AppKey/AppSecret/APIKey；平台上下文继续通过 `corp_id` 隔离。
- [x] **原则 VI — 文档统一归档规范**：保存为钉钉/飞书在线文档时复用现有归档配置和文档服务，报告包含生成时间、测试类型、目标地址、触发方、数据截止时间等元数据。
- [x] **原则 VII — 机器人话术分层管控**：报告推送复用现有机器人服务和 `speech_channel` 管控；外部群只发送受控摘要或报告链接，不输出敏感测试数据。
- [x] **原则 VIII — 中文文档与注释**：本计划、研究、数据模型、契约和 quickstart 均使用中文正文；协议字段、MCP Tool 名称、JSON Schema 字段和命令保留原文。

**Gate Result**: PASS，无宪法违背项，无需 Complexity Tracking 例外。

## Project Structure

### Documentation (this feature)

```text
specs/004-smart-test-center/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── mcp-tools.yaml
│   ├── http-api.yaml
│   └── cli.md
└── tasks.md              # 后续 /speckit.tasks 生成
```

### Source Code (repository root)

```text
mcp-platform/
├── src/
│   ├── models/
│   │   ├── test_task.py              # 测试任务、报告、指标、投递、定时计划 ORM
│   │   └── __init__.py               # 导入新模型供 create_all/Alembic 识别
│   ├── storage/
│   │   └── test_repository.py        # 测试任务、结果、报告、历史查询仓储
│   ├── services/
│   │   ├── test_service.py           # 统一测试任务编排、状态机、任务控制
│   │   ├── test_report_service.py    # 标准化测试报告生成和投递编排
│   │   ├── llm_service.py            # 大模型 APIKey 管理、提示词模板、AI 分析
│   │   └── test_engines/
│   │       ├── __init__.py
│   │       ├── swagger_parser.py     # Swagger/OpenAPI 解析
│   │       ├── api_engine.py         # 单接口、异常参数、组合调用测试
│   │       ├── performance_engine.py # 并发、压力、指标采集、分位统计
│   │       └── ui_engine.py          # 页面访问、元素识别、模拟操作、断言、截图
│   ├── router/
│   │   ├── mcp_router.py             # 增加 test.* MCP Tool 与 dispatch
│   │   └── test_router.py            # HTTP /api/v1/tests/* 触发和查询接口
│   ├── cli/
│   │   ├── registry.py               # 增加 test 命令组契约
│   │   └── commands/
│   │       └── test.py               # CLI test 命令执行器
│   ├── core/
│   │   └── config.py                 # 增加测试中心配置与大模型配置模型
│   └── container.py                  # 注入 TestService
├── migrations/
│   └── versions/
│       └── 0004_smart_test_center.py # 新增测试中心持久化表
└── tests/
    ├── unit/
    │   ├── test_swagger_parser.py
    │   ├── test_performance_metrics.py
    │   ├── test_test_service.py
    │   ├── test_llm_service.py
    │   └── test_ui_engine.py
    ├── contract/
    │   ├── test_smart_test_mcp_tools.py
    │   ├── test_smart_test_http_api.py
    │   └── test_smart_test_cli_contract.py
    └── integration/
        ├── test_smart_test_task_lifecycle.py
        ├── test_smart_test_report_delivery.py
        └── test_smart_test_entrypoint_consistency.py
```

**Structure Decision**: 采用独立 `test` 能力域 + 现有服务层复用方案。新增模块只通过 `TestService` 对外暴露，MCP、CLI、HTTP 三入口共享同一用例层；报告投递通过现有文档/机器人服务完成，不直接调用平台 adapter。

## Phase 0 Research Summary

研究输出见 [research.md](./research.md)。关键决策：

1. 智能测试中心作为独立辅助能力域接入。
2. 测试任务采用异步状态机和本地持久化。
3. Swagger/OpenAPI 解析使用结构化解析，兼容 OpenAPI 3.x 和 Swagger 2.0。
4. 接口功能测试与性能测试共用 HTTP 执行核心。
5. 页面自动化测试推荐 Python Playwright，并封装运行时缺失错误。
6. 大模型调度采用通用 OpenAI-compatible HTTP 适配。
7. 报告生成独立，投递复用现有机器人和文档服务。
8. 持久化新增专用测试表，避免污染现有 `report_tasks`。
9. MCP、CLI、HTTP 三入口统一落到同一服务契约。
10. 默认保护生产环境和破坏性接口。

## Phase 1 Design Summary

### Data Model

数据模型见 [data-model.md](./data-model.md)，核心实体包括：

- `TestTask`: 测试任务与状态机。
- `TestConfiguration`: 可复用测试配置与开关。
- `ParsedEndpoint`: Swagger/OpenAPI 解析接口。
- `EndpointDependency`: AI/规则生成的接口依赖。
- `TestExecutionResult`: 接口、性能、页面步骤执行记录。
- `PerformanceMetrics`: QPS、RT、响应时延、TP90/TP95/TP99、成功率、错误率、吞吐量。
- `UIAutomationScenario`: 页面自动化场景。
- `AIAnalysisLog`: 大模型分析日志。
- `TestReport`: 统一报告。
- `ReportDeliveryRecord`: 群推送/在线文档归档投递记录。
- `TestSchedule`: 定时批量测试计划。

### Contracts

- MCP Tool 契约：[contracts/mcp-tools.yaml](./contracts/mcp-tools.yaml)
- HTTP API 契约：[contracts/http-api.yaml](./contracts/http-api.yaml)
- CLI 契约：[contracts/cli.md](./contracts/cli.md)

### Quickstart

端到端验证流程见 [quickstart.md](./quickstart.md)，覆盖 MCP、CLI、HTTP 三种触发方式，以及报告推送/归档。

## Architecture Flow

```text
MCP / CLI / HTTP
      │
      ▼
TestService
      ├── TestConfiguration 校验与风险策略
      ├── LLMService：AI 解析、用例生成、场景生成、结果分析
      ├── SwaggerParser：接口列表、参数、方法、响应结构
      ├── ApiTestEngine：功能性、连通性、异常参数、组合调用
      ├── PerformanceEngine：并发、压力、QPS/RT/TP 指标采集
      ├── UIAutomationEngine：URL 访问、元素识别、模拟操作、断言、截图
      ├── TestRepository：任务、结果、日志、报告、定时计划持久化
      └── TestReportService
              ├── 生成统一报告
              ├── RobotService 推送钉钉/飞书群
              └── DocumentService 保存钉钉/飞书在线文档
```

## Risk Mitigation Plan

以下为智能测试中心新增风险预案，原有双平台文档、报告、机器人、Swagger、CLI 和平台联调风险保持不变。

| Risk | Impact | Mitigation | Verification |
|------|--------|------------|--------------|
| 大模型调用失败、超时或限流 | AI 场景生成、依赖分析、瓶颈分析和报告总结不可用 | `LLMService` 按配置重试；对可复用解析结果、场景生成结果和报告摘要使用缓存；失败后降级为非 AI 基础报告，并保留错误原因 | 单元测试覆盖超时、429、5xx、无效响应、缓存命中和降级状态 |
| Swagger/OpenAPI 在线地址无法访问 | 无法解析接口列表，阻塞接口测试 | `SwaggerParser` 先做网络可达性与内容类型判断；支持重试；支持本地 JSON/YAML 文件作为替代输入；解析失败写入可恢复错误 | 单元测试覆盖 URL 不可达、非规范内容、本地文件解析和重试记录 |
| 性能测试影响线上服务 | 可能压垮生产接口或触发业务副作用 | 强制配置测试环境；生产环境默认拒绝性能测试或要求显式确认；设置全局并发上限、请求总量上限、持续时间上限和速率限制 | 安全测试覆盖生产环境拒绝、并发上限、限流和破坏性接口跳过 |
| 页面自动化因 UI 结构变化失败 | 页面测试易出现误失败或中断 | `UIAutomationEngine` 捕获步骤级异常；支持有限重试；优先使用语义文本、角色、稳定属性等智能定位策略；失败时保留截图和错误日志 | 单元/集成测试覆盖定位失败、重试、失败截图和错误日志 |
| 测试报告内容过长 | 群消息、在线文档或导出结果可读性下降，甚至投递失败 | `TestReportService` 自动生成摘要加详情结构；长报告按章节分段；群消息只发送摘要和报告链接；在线文档保存完整详情 | 报告渲染测试覆盖长内容分段、摘要生成和详情链接 |
| 钉钉/飞书推送或归档失败 | 测试结果无法及时协作共享 | 投递层按配置重试；本地报告始终先保存；失败记录写入 `ReportDeliveryRecord`，支持后续重新推送或重新归档 | 集成测试覆盖机器人失败、文档失败、本地保存和重试投递 |

## Implementation Phases

### Phase A: 基础模型与配置

- 新增测试中心配置模型，覆盖测试类型、开关、并发、超时、环境、推送目标、大模型配置。
- 新增 ORM 模型、Alembic 迁移和仓储。
- 新增任务状态机和审计事件记录。

### Phase B: Swagger 接口自动化测试

- 新增 Swagger/OpenAPI 在线文档解析器。
- 新增接口用例生成、异常参数生成、组合依赖分析。
- 新增接口执行核心和结果记录。

### Phase C: 性能测试引擎

- 在 HTTP 执行核心上新增并发调度、持续时间、请求总量和速率采样。
- 计算 QPS、RT、响应时延、TP90/TP95/TP99、成功率、错误率、吞吐量。
- 生成性能瓶颈分析输入数据。

### Phase D: 页面自动化测试引擎

- 新增页面测试场景生成服务。
- 封装浏览器自动化执行、元素识别、模拟操作、步骤断言、截图和加载性能采集。
- 处理验证码、登录态缺失、弹窗和元素不可用等受限场景。

### Phase E: 大模型调度与统一报告

- 新增通用大模型调度服务、提示词模板、响应解析和失败降级。
- 新增统一报告引擎，支持精简版、完整版、自定义维度。
- 报告中明确区分测试事实和 AI 推断建议。

### Phase F: 入口与投递

- 增加 `test.*` MCP Tool。
- 增加 CLI `test` 命令组。
- 增加 HTTP `/api/v1/tests/*` 路由。
- 复用现有机器人推送和文档归档能力。
- 增加定时批量测试调度。

## Testing Strategy

- **单元测试**: Swagger 解析、用例生成、性能指标计算、AI 响应解析、状态机转换、报告渲染。
- **契约测试**: MCP Tool schema、HTTP OpenAPI 契约、CLI 命令参数与 MCP Tool 映射保持一致。
- **集成测试**: 创建任务 → 执行 mock 测试 → 生成报告 → 推送/归档 mock 平台 → 查询历史。
- **回归测试**: 保持现有 `document.*`、`report.*`、`robot.*`、Swagger 文档服务和 CLI 既有测试通过。
- **安全测试**: 验证密钥脱敏、生产环境风险策略、破坏性接口跳过、日志不输出 APIKey/Token。
- **性能测试**: 验证性能指标计算和测试任务不会阻塞 MCP/HTTP 状态查询。

## Post-Design Constitution Re-check

- [x] 新 MCP Tool 契约已定义，不使用私有协议扩展。
- [x] 钉钉/飞书平台操作仅通过现有服务层复用，不直接绕过官方 SDK adapter。
- [x] `test` 能力域独立，不侵入文档、报告、机器人内部实现。
- [x] 状态、结果、投递和控制操作均有持久化与审计设计。
- [x] 密钥与多租户配置走配置模型和请求上下文，不硬编码。
- [x] 报告归档遵循现有文档归档配置。
- [x] 机器人推送遵循现有话术分层策略。
- [x] 新增文档均为中文正文，技术契约字段保留原文。

**Gate Result**: PASS。

## Complexity Tracking

无宪法违背项，无需复杂度例外说明。
