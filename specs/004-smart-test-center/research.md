# Phase 0 Research: 智能测试中心

**Feature**: 004-smart-test-center  
**Date**: 2026-05-21  
**Scope**: 在原有架构完全不变、原有业务功能不受影响的前提下，新增统一可配置智能测试中心技术方案。

## 决策 1：智能测试中心作为独立辅助能力域接入

**Decision**: 新增独立 `test` 能力域，包含 `TestService`、测试引擎、测试仓储、测试路由、MCP Tool 和 CLI 命令组；不把测试逻辑混入现有 `document`、`report`、`robot` 能力域内部。

**Rationale**: 宪法原则 III 要求能力边界清晰。测试中心与现有文档、报告、机器人不同，属于辅助验证能力；它需要复用文档归档和机器人推送，但不应直接调用底层 adapter，也不应改变既有服务语义。

**Alternatives considered**:
- 复用 `ReportService` 承载测试任务：任务模型相似，但会污染报告生成领域，且测试任务有暂停、终止、重测、性能指标和页面截图等特殊语义。
- 将测试结果作为普通报告模板生成：可减少模块数量，但无法覆盖任务控制、历史状态、AI 分析日志和执行步骤级数据。

## 决策 2：测试任务执行采用异步任务模型与状态机

**Decision**: 测试任务采用异步创建、后台执行、状态查询、SSE 事件广播的模型，状态至少包括 `pending`、`processing`、`paused`、`terminated`、`completed`、`failed`、`scheduled`。

**Rationale**: Swagger 批量测试、性能测试和页面自动化测试都可能持续较久，必须避免阻塞 MCP/HTTP 请求。现有 `ReportService` 已证明异步任务 + 仓储状态 + SSE 进度广播适合项目风格。

**Alternatives considered**:
- 同步执行并直接返回完整报告：简单但会阻塞调用方，无法支持暂停、终止、定时批量和长耗时页面测试。
- 引入外部任务队列：能力更强，但当前项目以本地 SQLite/PostgreSQL + APScheduler 为主，引入外部队列会扩大部署复杂度。

## 决策 3：Swagger/OpenAPI 解析优先使用结构化解析与保守校验

**Decision**: Swagger 解析器通过 `httpx` 获取在线文档，使用 YAML/JSON 结构化解析，统一支持 OpenAPI 3.x 和 Swagger 2.0 的路径、方法、参数、请求体和响应结构提取；对无法解析或需要认证的地址返回可恢复错误。

**Rationale**: 项目已有 `httpx` 与 `PyYAML` 依赖，可避免用字符串拼接解析协议文档。接口解析属于测试输入准备阶段，必须可解释、可审计、可失败降级。

**Alternatives considered**:
- 新增完整 OpenAPI 校验库：校验更严格，但会增加依赖；计划阶段先以现有依赖实现解析，后续任务可按风险评估补充轻量校验库。
- 仅支持 OpenAPI 3.x：实现简单，但用户明确要求任意 Swagger 在线文档，需兼容 Swagger 2.0。

## 决策 4：接口功能测试与性能测试共用 HTTP 执行核心

**Decision**: 新增 HTTP 执行核心，功能测试使用它执行单接口、异常参数和组合调用；性能测试在其上增加并发控制、持续时间、请求总量、指标采集和分位统计。

**Rationale**: 两类测试都依赖请求构造、认证注入、超时、重试、响应摘要、错误分类和耗时统计。共用执行核心可减少重复，同时保持 Swagger 引擎与性能引擎职责清晰。

**Alternatives considered**:
- 分别实现两套请求执行器：隔离度高但重复大，后续认证、超时、错误处理容易出现不一致。
- 引入专用压测工具作为外部进程：能力强，但不利于 MCP/CLI/HTTP 三入口统一返回和本地持久化。

## 决策 5：页面自动化测试引擎优先采用 Playwright 方案

**Decision**: 页面自动化测试技术方案采用 Python Playwright 作为推荐浏览器自动化引擎，封装 URL 访问、元素识别、模拟点击/输入/跳转、断言、截图和加载性能采集；若运行环境未安装浏览器运行时，任务应给出明确依赖缺失错误。

**Rationale**: 页面测试需要真实浏览器能力，手写 HTTP 解析无法覆盖 DOM、弹窗、表单和截图。Playwright 在 Python 生态中成熟，适合异步执行和跨浏览器扩展。

**Alternatives considered**:
- Selenium：生态成熟，但异步集成和现代浏览器上下文管理较重。
- 仅用 httpx + HTML 解析：依赖少，但无法完成点击、输入、弹窗、截图和加载性能采集。

## 决策 6：大模型调度服务采用通用 OpenAI-compatible HTTP 适配

**Decision**: 新增大模型调度服务，支持配置 `api_url`、`api_key`、模型名称、超时和提示词模板；默认按通用 HTTP JSON 调用模式设计，优先兼容 OpenAI-compatible `/chat/completions` 响应，并保留自定义响应解析扩展点。

**Rationale**: 用户要求可配置通用大模型 APIKey 与请求地址，不能绑定单一厂商。现有配置已有 `llm_api_url`、`llm_api_key` 基础字段，可扩展为测试中心专用配置或复用全局配置。

**Alternatives considered**:
- 固定某个大模型 SDK：开发快但与“通用可配置”冲突。
- 只生成静态规则用例，不调用大模型：可离线运行，但无法满足 AI 解析、场景生成和智能分析要求。

## 决策 7：报告生成采用统一报告引擎并复用现有机器人/文档服务

**Decision**: 新增 `TestReportService` 或 `TestReportRenderer` 生成统一报告内容，然后通过现有 `RobotService` 推送群消息，通过现有 `DocumentService` 创建/写入钉钉或飞书在线文档。

**Rationale**: 宪法原则 VI 要求文档归档，原则 VII 要求机器人话术分层。复用服务层可避免测试中心直接依赖钉钉/飞书底层 adapter，保持平台隔离和审计一致。

**Alternatives considered**:
- 测试中心直接调用钉钉/飞书 adapter：路径短但违反能力边界。
- 报告只落本地文件：实现简单但不能满足群推送和在线文档归档。

## 决策 8：本地持久化新增专用测试表

**Decision**: 新增测试任务、测试步骤/结果、AI 分析记录、测试报告、报告投递记录和定时测试计划等本地持久化表，使用 SQLAlchemy async + Alembic 迁移，兼容 SQLite/PostgreSQL。

**Rationale**: 需求明确要求测试日志、历史记录、任务状态管理、历史报告查询和重测。复用 `report_tasks` 会导致字段语义膨胀，专用表更清晰。

**Alternatives considered**:
- 全部存 JSON 文件：迁移简单但查询能力弱，难以支持历史筛选、状态管理和并发更新。
- 扩展 `report_tasks`：短期省表，但测试任务类型和结果结构复杂，不利于维护。

## 决策 9：三种触发入口统一落到同一服务契约

**Decision**: MCP Tool、CLI 命令和 HTTP 路由都调用同一 `TestService` 用例层；CLI 继续走 `CLIClient.call_tool()` 调 MCP Tool，HTTP 路由用于网页后台和外部系统直接触发。

**Rationale**: 现有项目已经建立 MCP/CLI 契约对齐测试。统一服务契约可确保三种入口行为一致，减少多入口漂移。

**Alternatives considered**:
- CLI 直接调用 HTTP 测试路由：会绕开现有 MCP 工具体系和契约测试。
- MCP、CLI、HTTP 分别实现业务逻辑：容易产生行为不一致。

## 决策 10：安全策略默认保护生产与破坏性接口

**Decision**: 测试配置必须包含环境标识和风险策略；对可能写入、删除、扣费或批量变更的接口默认跳过或要求显式确认，性能测试默认限制并发、持续时间和请求总量上限。

**Rationale**: 智能测试中心会主动调用外部接口和页面操作，存在误触发风险。需求要求不影响现有服务正常运行，必须在测试中心内部设置保护栏。

**Alternatives considered**:
- 完全信任用户输入：灵活但风险不可控。
- 禁止所有非 GET 接口：安全但无法满足组合调用和真实业务流测试。
