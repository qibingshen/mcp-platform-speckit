# Implementation Plan: MCP 接口标准化文档补充

**Branch**: `001-mcp-core-modules` | **Date**: 2026-05-20 | **Spec**: `specs/001-mcp-core-modules/spec.md`
**Input**: 原有整体架构、双平台适配、技术方案保持不变；仅补充类 Swagger 格式完整 MCP 接口文档。

## Summary

在不改动既有业务逻辑、服务架构和平台适配实现的前提下，补充当前项目所有对外 MCP Tool 的标准化接口文档。文档按文档操作类、报告生成类、机器人对话类分组，覆盖接口名称、功能描述、请求参数、参数类型、必填性、默认值、响应结构、统一状态码/错误码、请求示例、成功响应示例、失败响应示例，并明确钉钉/飞书通用字段与平台特有字段。

权威文档目录确定为：`mcp-platform/docs/mcp-api.md`。机器可读合同同步存放于：`specs/001-mcp-core-modules/contracts/mcp-tools.swagger.json`。

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI, Pydantic v2, SQLAlchemy async, MCP HTTP+SSE, Jinja2, APScheduler
**Storage**: 文档变更不新增存储；现有 SQLite/PostgreSQL + Alembic 保持不变
**Testing**: 文档 JSON 合同使用 Python `json` 解析校验；现有代码可继续使用 `pytest` / `ruff`
**Target Platform**: Windows/Linux 服务端，本地调试 + Docker + systemd
**Project Type**: Web service / MCP HTTP server
**Performance Goals**: 不改变运行时性能目标；文档写入 P95 <= 5s、机器人推送 P95 <= 2s 的既有目标保持
**Constraints**: 不修改业务逻辑；不新增 MCP Tool；不改动适配器抽象；文档必须与当前 `mcp_router.TOOLS` 和 `_dispatch` 返回结构一致
**Scale/Scope**: 当前 12 个 MCP Tool、3 个模块分类、1 份 Markdown 权威文档、1 份 Swagger-like JSON 合同

## Constitution Check

依据《钉钉MCP中控服务 Constitution v1.0.0》逐项核查：

- [x] **原则 I — MCP 协议标准化**：本次补充的是 Tool 契约文档，逐项列出 name/description/input schema/response/error 示例；无新增私有协议扩展。
- [x] **原则 II — 钉钉官方 SDK 优先**：仅文档补充，不改平台 SDK 访问方式。
- [x] **原则 III — 能力边界清晰分层**：接口文档按文档操作、报告生成、机器人对话三类分组，保持能力边界。
- [x] **原则 IV — 可观测性与操作留痕**：文档列出失败响应 trace_id 和写操作审计相关字段，未削弱审计要求。
- [x] **原则 V — 配置驱动多租户隔离**：文档明确 `platform`、`corp_id`、钉钉/飞书配置字段含义，不引入硬编码密钥。
- [x] **原则 VI — 文档统一归档规范**：文档说明 `dir_path`、`target_dir_path` 和归档目录配置语义。
- [x] **原则 VII — 机器人话术分层管控**：机器人接口保留 `speech_channel`，并说明 external 禁止输出内部数据。

## Project Structure

### Documentation (this feature)

```text
specs/001-mcp-core-modules/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── doc_tools.json
    ├── report_tools.json
    ├── robot_tools.json
    └── mcp-tools.swagger.json

mcp-platform/
├── README.md
└── docs/
    └── mcp-api.md
```

### Source Code (repository root)

```text
mcp-platform/
├── src/
│   ├── router/mcp_router.py
│   ├── ports/models.py
│   └── core/errors.py
├── docs/mcp-api.md
└── README.md
```

**Structure Decision**: 本次仅补充文档与合同文件，不新增运行时代码目录。正式人工阅读入口放在 `mcp-platform/docs/`，机器可读合同放在 Spec Kit feature 的 `contracts/` 目录，二者共同作为后续开发对齐依据。

## Complexity Tracking

无宪法例外，无复杂度豁免。

## Phase 0 Research

已完成，见 `research.md` 的 “R11：MCP 接口文档标准化策略”。

## Phase 1 Design & Contracts

已完成：

- `mcp-platform/docs/mcp-api.md`：类 Swagger Markdown 接口文档。
- `specs/001-mcp-core-modules/contracts/mcp-tools.swagger.json`：机器可读 Swagger-like 合同。
- `data-model.md`：补充接口文档实体模型。
- `quickstart.md`：补充接口文档验收流程。

## Post-Design Constitution Check

- [x] 文档未新增/修改 Tool，当前实现接口仍由 `mcp_router.TOOLS` 驱动。
- [x] 文档按模块归类，明确通用字段和平台特有字段。
- [x] 错误码与 `core/errors.py` 当前 MCPError 子类保持一致。
- [x] README 已增加接口文档入口，降低后续开发偏离风险。
