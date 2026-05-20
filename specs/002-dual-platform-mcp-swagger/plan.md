# Implementation Plan: 双平台办公 MCP 服务与 Swagger 在线文档

**Branch**: `003-dual-platform-mcp-swagger` | **Date**: 2026-05-20 | **Spec**: [spec.md](spec.md)  
**Input**: Feature specification from `/specs/002-dual-platform-mcp-swagger/spec.md`

## Summary

在不改变既有主体架构和业务链路的前提下，继续沿用当前 FastAPI + MCP HTTP/SSE 后端、五层分层架构和双平台适配器体系：MCP 协议接入层负责统一 Tool 契约与调用入口，业务调度层复用文档、报告、机器人服务，平台抽象接口层保持 `DocumentPort` / `ReportPort` / `RobotPort`，平台适配实现层继续隔离 DingTalk / Feishu 差异，底层支撑层继续提供配置、鉴权、令牌、存储、日志、调度和健康检查。

新增 Swagger 在线文档作为独立附属能力：新增 `docs_service` 轻量 HTTP 应用和独立 uvicorn 运行单元，从运行时 MCP Tool 注册表、Pydantic schema、统一错误码表和代码注解/元数据聚合生成 OpenAPI 文档，挂载 Swagger UI 静态页面；通过全局配置控制启停、端口、访问路径和环境策略。Swagger Try it out 调试请求必须转发/调用既有 MCP HTTP Tool 链路，不新增业务处理入口，不改变双平台授权、令牌管理、数据流转、对话 FSM、报告模板渲染或文档操作底层逻辑。

## Technical Context

**Language/Version**: Python 3.11+（当前项目约束；本地可运行于 Python 3.12）  
**Primary Dependencies**: FastAPI, Pydantic v2, SQLAlchemy async, Alembic, uvicorn, Jinja2, APScheduler, structlog, httpx, DingTalk 官方 SDK, Feishu `lark-oapi`; Swagger UI/OpenAPI 优先复用 FastAPI 内置 OpenAPI 生成能力和 Swagger UI 资源  
**Storage**: 现有 SQLite/PostgreSQL + SQLAlchemy async + Alembic；新增 Swagger 文档不新增业务持久化，仅生成态 OpenAPI 文档和运行时配置  
**Testing**: pytest, pytest-asyncio, pytest-cov, FastAPI TestClient, ruff  
**Target Platform**: Linux/Windows 本地调试、后台常驻进程、轻量容器部署  
**Project Type**: Python web-service / MCP middleware  
**Performance Goals**: 文档写入 P95 <= 5s；机器人推送 P95 <= 2s；报告生成 <= 60s 或转异步；Swagger 文档启用后 5s 内可访问；OpenAPI 生成不得阻塞核心 MCP 主服务启动  
**Constraints**: 主体五层架构不变；MCP Tool 契约全局统一；Swagger 是附属能力，可关闭；文档端口冲突不得影响 MCP 主服务；密钥不得硬编码；所有副作用请求保留审计日志和 trace_id  
**Scale/Scope**: 当前 2 个办公平台、3 个核心能力域、12 个 MCP Tool 起步；设计保留未来同类办公平台适配器扩展入口

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

依据《钉钉MCP中控服务 Constitution v1.0.0》逐项核查：

- [x] **原则 I — MCP 协议标准化**：核心对外能力继续通过标准 MCP Tool 暴露；Swagger 仅描述和调试现有 MCP 契约，不新增替代业务协议；OpenAPI 由 MCP Tool `name` / `description` / `input_schema` 和统一响应/错误模型生成。
- [x] **原则 II — 钉钉官方 SDK 优先**：不改变钉钉适配器和授权实现；钉钉调用继续使用官方 SDK。Feishu 适配继续由独立 Feishu adapter 处理，不影响本原则对 DingTalk 的约束。
- [x] **原则 III — 能力边界清晰分层**：文档、报告、机器人三大能力域不互相直接调用底层实现；Swagger 新增为 `docs` 附属支撑模块，仅读取契约元数据和代理 MCP 调用，不归入核心业务域。
- [x] **原则 IV — 可观测性与操作留痕**：Swagger 页面访问记录普通访问日志；Try it out 触发业务写操作时必须经 MCP Tool 链路产生原有审计日志、trace_id 和错误响应。
- [x] **原则 V — 配置驱动多租户隔离**：新增文档启停、端口、路径、环境策略均进入 `GlobalSettings` / YAML / env 覆盖；不硬编码 AppKey/AppSecret，不改变租户隔离。
- [x] **原则 VI — 文档统一归档规范**：报告和文档生成继续归档到配置路径；Swagger 文档为接口说明页面，不生成业务文档，不改变归档规则。
- [x] **原则 VII — 机器人话术分层管控**：机器人闲聊与功能指令自动分流；话术配置和内外部分层逻辑继续保持在机器人/FSM 服务内，Swagger 不接触话术内容。

**Post-Design Re-check**: PASS。Phase 1 设计仍以运行时 MCP Tool 作为唯一执行契约；Swagger 仅新增独立文档服务、配置模型、OpenAPI 生成器和契约测试，不引入核心架构违规项。

## Project Structure

### Documentation (this feature)

```text
specs/002-dual-platform-mcp-swagger/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── swagger-docs.openapi.json
│   └── error-codes.json
└── tasks.md              # 由 /speckit.tasks 后续生成
```

### Source Code (repository root)

```text
mcp-platform/
├── src/
│   ├── main.py                         # 核心 MCP 主服务入口保持不变，仅挂接 docs 启动协调
│   ├── router/
│   │   ├── mcp_router.py               # MCP Tool 注册表与执行入口，继续作为运行时契约源
│   │   ├── webhook_router.py
│   │   ├── internal_router.py
│   │   └── health_router.py
│   ├── services/                       # 文档/报告/机器人业务调度保持原有职责
│   ├── ports/                          # DocumentPort / ReportPort / RobotPort 保持稳定
│   ├── adapters/
│   │   ├── dingtalk/                   # DingTalk 授权、令牌、文档、机器人适配保持不变
│   │   ├── feishu/                     # Feishu 授权、令牌、文档、机器人适配保持不变
│   │   └── mock/
│   ├── core/
│   │   ├── config.py                   # 新增 SwaggerDocsConfig / 全局配置项
│   │   ├── errors.py                   # 统一错误码表和 OpenAPI 错误 schema 来源
│   │   ├── auth.py
│   │   ├── logging.py
│   │   └── tracing.py
│   ├── docs/
│   │   ├── app.py                      # 独立 Swagger 文档 FastAPI 应用工厂
│   │   ├── openapi_builder.py          # 从 MCP Tool/错误码/注解聚合 OpenAPI
│   │   ├── ui.py                       # Swagger UI 路由和静态资源挂载
│   │   ├── proxy.py                    # Try it out 到核心 MCP HTTP 的受控代理
│   │   └── metadata.py                 # 代码注解/接口分组/示例元数据定义
│   └── storage/                        # 不新增 Swagger 持久化表
├── config/
│   ├── config.yaml.example             # 增补 swagger_docs_* 配置示例
│   ├── archive.yml
│   └── templates/
├── tests/
│   ├── contract/
│   │   ├── test_swagger_docs_contract.py
│   │   └── test_mcp_api_docs_alignment.py
│   ├── unit/
│   │   ├── test_swagger_docs_config.py
│   │   ├── test_openapi_builder.py
│   │   └── test_robot_intent_routing.py
│   └── integration/
│       └── test_swagger_docs_service.py
└── docs/
    └── mcp-api.md                      # 人类可读接口文档继续与运行时契约对齐
```

**Structure Decision**: 选择单一后端服务仓库结构，不新增前端工程。Swagger UI 作为 `src/docs` 附属 HTTP app 提供，核心业务代码仍在现有 router/services/ports/adapters/storage 分层内演进。

## Phase 0: Research Summary

关键技术决策已固化于 [research.md](research.md)：

- 复用 FastAPI OpenAPI/Swagger UI 能力，新增独立 docs app 和 docs uvicorn server。
- 运行时 MCP Tool 注册表是文档生成的事实来源，代码注解/metadata 只补充分组、示例、说明。
- Try it out 通过受控代理调用 `/mcp/tools/call`，不复制业务逻辑。
- Swagger 配置进入 `GlobalSettings`，支持 YAML 和环境变量覆盖。
- 全局错误码从 `src.core.errors` 单一来源导出并写入 OpenAPI components。

## Phase 1: Design Summary

设计产物：

- [data-model.md](data-model.md)：定义 SwaggerDocsConfig、OpenApiDocument、SwaggerInterfaceDocument、McpToolMetadata、GlobalErrorCode、SwaggerTryItOutRequest 等生成态/配置态模型。
- [contracts/swagger-docs.openapi.json](contracts/swagger-docs.openapi.json)：定义独立文档服务暴露的 `/swagger`、`/docs`、`/openapi.json`、`/swagger/try-it-out` 契约。
- [contracts/error-codes.json](contracts/error-codes.json)：统一错误码表，供 OpenAPI components、MCP 错误响应和契约测试同步校验。
- [quickstart.md](quickstart.md)：覆盖本地调试、文档端口配置、生产关闭、端口冲突验证、Try it out 联调、测试命令和部署要点。
- [risk-analysis.md](risk-analysis.md)：保留原有平台、权限、网络、凭证和性能风险预案，并新增 Swagger 端口冲突、文档同步、生产暴露、跨域链路和真实写操作专项风险控制。

## Implementation Approach

1. **配置扩展**：在 `GlobalSettings` 增加 `swagger_docs_enabled`、`swagger_docs_host`、`swagger_docs_port`、`swagger_docs_paths`、`swagger_docs_openapi_path`、`swagger_docs_try_it_out_enabled`、`swagger_docs_environment_policy`。配置加载沿用 YAML + env 覆盖，启动校验使用 Pydantic。
2. **OpenAPI 聚合**：新增 `src/docs/openapi_builder.py`，读取 `src.router.mcp_router.TOOLS`、统一错误码表、响应模型、示例 metadata，生成 OpenAPI 3.1 文档；每个 MCP Tool 映射为文档项或虚拟操作，真实执行仍指向 `/mcp/tools/call`。
3. **Swagger UI 服务**：新增 `src/docs/app.py` 创建独立 FastAPI app，仅挂载 Swagger UI、OpenAPI JSON 和 Try it out 代理；主服务 `lifespan` 中在配置开启时启动独立 uvicorn server task，配置关闭时不监听端口。
4. **解耦与降级**：docs server 端口占用或启动失败时记录结构化日志 `swagger_docs_start_failed`，不得终止核心 MCP 主服务；生产环境可通过配置关闭 docs。
5. **Try it out 链路**：网页调试请求校验鉴权头和 payload 后，使用本机 HTTP 或 ASGI client 调用核心 `/mcp/tools/call`；必须透传 trace/correlation 信息，必须保留原 MCP 错误响应。
6. **错误码标准化**：整理 `missing_required_field`、`invalid_platform`、`platform_disabled`、`unauthorized`、`permission_denied`、`resource_not_found`、`platform_api_error`、`rate_limit_exceeded`、`sse_capacity_exceeded`、`internal_error` 等全局错误码；OpenAPI components 和 Markdown 文档均引用同一来源。
7. **测试优先**：先添加契约测试确保 docs OpenAPI 工具数量等于 runtime `TOOLS`，错误码表一致；再添加配置、端口关闭/冲突、Try it out 代理、机器人分流、报告无在线编辑入口的单元/集成测试。
8. **部署补全**：更新 README/config/docker-compose/.env 示例，说明主服务端口与文档服务端口、开发启用、生产关闭、健康检查、容器暴露端口和常驻进程管理。

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| 无 | 本方案无宪法违规项 | 不适用 |
