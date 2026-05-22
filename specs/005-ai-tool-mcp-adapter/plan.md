# Implementation Plan: 通用化 AI 工具 MCP 接入适配

**Branch**: `005-ai-tool-mcp-adapter` | **Date**: 2026-05-22 | **Spec**: [spec.md](spec.md)  
**Input**: Feature specification from `/specs/005-ai-tool-mcp-adapter/spec.md`

## Summary

在不改变原有整体架构、业务模块、测试体系、运维规则和消息推送逻辑的前提下，搭建通用 AI 客户端适配架构。方案是在现有 MCP 路由和 `_dispatch` 业务分发链路之前增加“通用 MCP 协议适配网关层”：统一完成客户端握手认证、客户端识别、协议差异解析、参数转换、权限管控、调用限流、并发连接调度、审计统计和响应封装；业务执行仍转发至现有文档、报告、机器人、测试、推送等服务链路。

技术方案采用配置化协议适配规则库，按工具类别、单独工具、连接方式和协议版本管理差异；新增同类 AI 工具时优先通过配置模板与规则库接入，不改核心业务逻辑。

## Technical Context

**Language/Version**: Python 3.11+（当前项目约束，本地可运行于 Python 3.12）  
**Primary Dependencies**: FastAPI、Pydantic v2、SQLAlchemy async、PyYAML、structlog、uvicorn、现有 MCP 相关依赖  
**Storage**: 继续使用现有 SQLite/PostgreSQL + SQLAlchemy async；新增 AI 客户端会话、调用记录和统计聚合相关表或模型  
**Testing**: pytest、pytest-asyncio、ruff；新增 contract/unit/integration 测试覆盖网关、适配规则、权限限流、审计统计、全品类 AI 工具适配专项验收和原业务回归  
**Target Platform**: 后端 Web Service，支持本地调试、容器部署、服务常驻部署  
**Project Type**: 单体后端服务 + CLI + 配置化 MCP 网关模块  
**Performance Goals**: 网关适配层 P95 开销控制在 100ms 内；审计记录 95% 在调用完成后 5 秒内可查询；多客户端并发连接不突破配置上限并具备背压  
**Constraints**: 原有业务模块、测试体系、运维规则、推送逻辑不做破坏性变更；不同客户端仅协议层差异化；敏感配置不得硬编码；所有新增文档与注释使用中文  
**Scale/Scope**: 覆盖至少 5 类 AI 客户端形态、12 个主流或模拟客户端的能力发现、8 个实际业务调用验证；所有既有可开放业务能力纳入能力目录

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

依据《钉钉MCP中控服务 Constitution v1.1.0》逐项核查：

- [x] **原则 I — MCP 协议标准化**：计划继续要求所有对外 Tool 包含 `name` / `description` / `inputSchema`，网关负责 JSON Schema 校验、协议版本识别和统一 MCP 错误响应。
- [x] **原则 II — 钉钉官方 SDK 优先**：本功能不新增钉钉核心 API 调用方式；原有钉钉文档、机器人、推送链路继续通过既有官方 SDK 适配器执行。
- [x] **原则 III — 能力边界清晰分层**：AI 适配网关只做协议接入、管控和路由，不直接实现文档、报告、机器人、测试业务；业务执行统一转发至现有 Service 和 `_dispatch` 分发链路。
- [x] **原则 IV — 可观测性与操作留痕**：新增 AI 客户端调用记录、客户端类型标记、trace_id、耗时、结果、失败原因和分类统计；有副作用操作继续写入审计日志。
- [x] **原则 V — 配置驱动多租户隔离**：客户端档案、适配规则、权限策略、限流策略、版本兼容策略通过 YAML/.env 配置管理，不写死密钥或租户信息。
- [x] **原则 VI — 文档统一归档规范**：本功能不改变报告与文档归档规则；由原有报告/文档服务继续执行配置指定路径归档。
- [x] **原则 VII — 机器人话术分层管控**：本功能不改变机器人话术逻辑；AI 客户端调用机器人能力前增加权限和副作用保护。
- [x] **原则 VIII — 中文文档与注释**：本计划、研究、数据模型、契约、quickstart 均使用中文正文；协议字段、JSON 字段、命令和路径保留原文。

**Gate Result**: PASS。无宪法违反项，无需复杂度豁免。

## Project Structure

### Documentation (this feature)

```text
specs/005-ai-tool-mcp-adapter/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── ai-client-config-template.yaml
│   ├── mcp-gateway-contract.md
│   └── operations-contract.md
└── tasks.md
```

### Source Code (repository root)

```text
mcp-platform/
├── src/
│   ├── router/
│   │   ├── mcp_router.py                 # 保留现有 MCP 工具路由，接入网关流程
│   │   └── internal_router.py            # 增加内部运维统计查询入口
│   ├── services/
│   │   ├── ai_gateway/                   # 新增：握手、适配、权限、限流、响应封装
│   │   │   ├── gateway.py
│   │   │   ├── client_identifier.py
│   │   │   ├── protocol_adapter.py
│   │   │   ├── policy_engine.py
│   │   │   ├── rate_limiter.py
│   │   │   ├── response_formatter.py
│   │   │   └── connection_manager.py
│   │   ├── document_service.py           # 原业务链路保持不变
│   │   ├── report_service.py             # 原业务链路保持不变
│   │   ├── robot_service.py              # 原业务链路保持不变
│   │   └── test_service.py               # 原业务链路保持不变
│   ├── schemas/
│   │   └── ai_gateway.py                 # 新增：客户端、策略、握手、调用上下文 schema
│   ├── models/
│   │   └── ai_client.py                  # 新增：会话、调用记录、统计聚合 ORM
│   ├── storage/
│   │   └── ai_client_repository.py       # 新增：追加写入调用记录与统计查询
│   └── core/
│       └── config.py                     # 扩展：AI 客户端配置模型与 env 覆盖
├── config/
│   └── ai-clients.example.yaml           # 新增：通用接入配置模板
└── tests/
    ├── contract/
    │   └── test_ai_gateway_contract.py
    ├── integration/
    │   └── test_ai_gateway_flow.py
    └── unit/
        ├── test_ai_protocol_adapter.py
        ├── test_ai_policy_engine.py
        ├── test_ai_rate_limiter.py
        └── test_ai_invocation_repository.py
```

**Structure Decision**: 选择在现有 `mcp-platform` 单体后端内新增 `services/ai_gateway` 分层，不拆新服务、不重写业务服务。这样可以复用现有 FastAPI、配置、审计、数据库、SSE 和容器装配能力，同时满足“接入适配模块与核心业务解耦”。

## Phase 0: Research

**Output**: [research.md](research.md)

已完成决策：

- 采用“通用 MCP 网关 + 协议适配规则库 + 原业务分发链路”。
- 客户端差异通过配置化协议适配规则库表达。
- 权限管控采用“工具类别 + 单独工具 + 能力分组 + 频率窗口”的组合模型。
- 审计统计扩展现有审计能力，新增客户端分类调用记录。
- 并发连接调度复用 FastAPI async 能力，增加客户端维度连接限制与背压策略。
- 连接配置模板使用 YAML/.env 组合，保留技术契约字段原文。

## Phase 1: Design & Contracts

**Output**:

- [data-model.md](data-model.md)
- [contracts/mcp-gateway-contract.md](contracts/mcp-gateway-contract.md)
- [contracts/ai-client-config-template.yaml](contracts/ai-client-config-template.yaml)
- [contracts/operations-contract.md](contracts/operations-contract.md)
- [quickstart.md](quickstart.md)

设计要点：

- `AIClientProfile` 表达客户端或工具类别档案。
- `ProtocolAdapterRule` 表达通信规则、鉴权方式、数据编解码格式、参数映射和响应封装。
- `ClientAccessPolicy` 表达黑白名单、权限分组、副作用保护和限流配置。
- `AIClientSession` 表达握手后的连接上下文。
- `AIClientInvocationRecord` 表达每次外部 AI 客户端调用的分类审计记录。
- `ClientUsageAggregate` 表达按客户端类型、工具、能力和时间窗口的统计数据。

## Post-Design Constitution Check

- [x] **原则 I — MCP 协议标准化**：契约明确 `/mcp/initialize`、`/mcp/tools/list`、`/mcp/tools/call`、`/mcp/events` 和统一错误结构；能力清单继续要求 `name` / `description` / `inputSchema`。
- [x] **原则 II — 钉钉官方 SDK 优先**：设计不新增钉钉 API 访问路径，推送和文档写入仍通过现有适配器。
- [x] **原则 III — 能力边界清晰分层**：数据模型和契约均声明协议适配规则不承载核心业务逻辑，业务调用只转发至现有链路。
- [x] **原则 IV — 可观测性与操作留痕**：数据模型新增 `AIClientInvocationRecord` 和 `ClientUsageAggregate`，契约定义内部查询接口。
- [x] **原则 V — 配置驱动多租户隔离**：配置模板使用 YAML + env 占位符，敏感字段脱敏，未知客户端默认最小权限。
- [x] **原则 VI — 文档统一归档规范**：quickstart 要求回归验证归档与推送规则保持不变。
- [x] **原则 VII — 机器人话术分层管控**：权限策略对机器人发送、广播等副作用能力可显式保护。
- [x] **原则 VIII — 中文文档与注释**：所有新增计划产物正文为中文。

**Gate Result**: PASS。无未解决澄清项，无宪法违反项。

## Complexity Tracking

无宪法违反项，无需复杂度豁免。

## Risk Notes

| Risk | Mitigation |
|---|---|
| 多客户端协议差异导致响应标准漂移 | 以 `ProtocolAdapterRule` 和契约测试固定请求归一与响应封装 |
| AI 客户端高频调用冲击测试、推送、报告能力 | 在网关层加入按客户端类型、单独工具、能力分组的限流和并发连接调度 |
| 审计数据膨胀影响查询 | 调用记录按时间、客户端类型、能力分组建索引；统计聚合可由原始记录重建 |
| 新增网关影响既有 MCP 调用 | 采用包裹式接入，保留原 `_dispatch` 业务分发；增加回归测试覆盖原业务、测试、运维、推送规则 |
| 未知客户端误获得高风险能力 | 未知客户端默认最小权限，高风险副作用能力必须显式授权 |
| 各类工具协议持续迭代更新导致适配滞后 | 预留版本适配接口和版本兼容策略，通过 `ProtocolAdapterRule` 与 `version_policies` 快速迭代适配新规范 |
| 大量客户端并发接入造成服务资源挤占 | 设置全局、客户端类型、单独客户端和 SSE 连接上限，并引入请求队列缓冲与背压响应机制 |
| 不同工具数据格式差异引发解析异常 | 通过协议适配层、参数转换层和响应封装层分层隔离格式差异，增加统一异常兜底和可诊断错误返回 |
| 未知或非法客户端恶意接入 | 强化握手认证、客户端识别、黑名单和最小权限默认策略，拦截未授权陌生连接并记录审计事件 |
| 工具功能调用权限越界 | 在每一次工具调用进入原业务分发前按预设权限规则校验客户端、能力分组、副作用和限流状态 |

## Phase 2 Preview

`/speckit.tasks` 应将实现拆分为：

1. AI 客户端配置模型与模板。
2. 协议适配规则库加载与匹配。
3. 握手认证与客户端识别。
4. 参数转换、结果封装和统一错误。
5. 权限策略、黑白名单、能力分组和限流。
6. 调用记录、统计聚合和内部查询接口。
7. 并发连接调度和 SSE 连接治理。
8. 现有 MCP 路由网关接入。
9. 契约、单元、集成、并发、版本兼容、跨工具格式解析和专项验收测试。
10. 中文文档与运维说明更新。
