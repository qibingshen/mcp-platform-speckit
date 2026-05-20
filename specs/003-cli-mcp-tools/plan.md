# Implementation Plan: 双平台办公 MCP 服务、Swagger 在线文档与 CLI 命令行工具

**Branch**: `003-cli-mcp-tools` | **Date**: 2026-05-20 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/003-cli-mcp-tools/spec.md`

## Summary

本方案在原有 MCP 主服务、双平台适配、报告生成、机器人消息和 Swagger 在线文档架构不变的前提下，新增独立 CLI 命令行工具。CLI 仅作为辅助运维与快速调用入口，优先级低于 MCP 标准调用和 Swagger 网页接口调用；CLI 业务命令必须映射到既有 MCP Tool 或服务内置接口，统一复用配置中心、异常模型、日志体系、鉴权权限校验和 trace 语义。

技术上新增 `src/cli/` 命令解析层、CLI 调用客户端、配置写入与诊断服务、输出格式化器和打包入口。业务写操作默认通过 HTTP 调用主服务 `/mcp/tools/call`，运维诊断通过 `/health`、`/ready`、`/internal/*` 和配置文件读取完成；本地开发场景可复用同一 CLI 包以项目本地方式调用，独立分发场景通过服务地址或配置路径定位目标服务。

## Technical Context

**Language/Version**: Python 3.11+  
**Primary Dependencies**: FastAPI、Pydantic v2、SQLAlchemy async、Alembic、uvicorn、httpx、PyYAML、python-dotenv、structlog、APScheduler、DingTalk 官方 SDK、Feishu `lark-oapi`；CLI 优先采用 Python 标准库 `argparse`，避免新增运行时依赖  
**Storage**: 继续使用现有 SQLite/PostgreSQL + SQLAlchemy async + Alembic；CLI 不新增业务持久化表，仅读写现有 YAML/.env 配置和调用既有服务接口  
**Testing**: pytest、pytest-asyncio、respx/httpx mock、ruff；新增 CLI unit/contract/integration 测试  
**Target Platform**: Windows PowerShell、本地开发终端、容器内 shell、Linux 服务常驻环境；CLI 独立分发包需支持跨终端调用  
**Project Type**: Python web-service + auxiliary CLI  
**Performance Goals**: CLI 本地帮助和参数校验 P95 <= 300ms；CLI 状态检查 P95 <= 2s；CLI 业务调用额外开销 <= 500ms；报告生成仍遵守既有 <= 60s 业务基线  
**Constraints**: 不改变 MCP 主服务、双平台 adapter、Swagger docs service、授权和审计主链路；CLI 不新增独立权限体系；CLI 文档、帮助、注释必须中文；密钥不得明文输出；生产策略不得被 CLI 绕过  
**Scale/Scope**: 覆盖 7 组 CLI 命令：服务运维、平台配置、文档操作、报告生成、机器人消息、文档服务管理、日志诊断与自检；覆盖现有 12 个 MCP Tool 和健康/诊断类运维能力

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

依据《钉钉MCP中控服务 Constitution v1.1.0》逐项核查：

- [X] **原则 I — MCP 协议标准化**：CLI 不新增业务协议，业务调用通过现有 `/mcp/tools/call` 和 `TOOLS` 契约执行；新增 CLI 输出契约仅包装同一结果与错误结构。
- [X] **原则 II — 钉钉官方 SDK 优先**：CLI 不直接调用钉钉 SDK；所有平台业务操作仍由现有 adapter 和官方 SDK 路径执行。
- [X] **原则 III — 能力边界清晰分层**：CLI 归属辅助入口层，只做命令解析、参数校验、配置写入和远程调用编排，不直接引用文档/报告/机器人底层实现。
- [X] **原则 IV — 可观测性与操作留痕**：CLI 透传或生成 trace_id；有副作用业务操作走 MCP 主链路并产生既有审计日志；CLI 本地诊断日志支持级别控制和静默模式。
- [X] **原则 V — 配置驱动多租户隔离**：CLI 只读写现有配置模型和环境变量，不硬编码密钥；多企业上下文沿用 `corp_id` / app_id 配置隔离。
- [X] **原则 VI — 文档统一归档规范**：CLI 报告和文档业务调用必须传递既有归档参数或使用配置默认归档路径，不在服务外创建游离文档。
- [X] **原则 VII — 机器人话术分层管控**：CLI 机器人命令必须传递或默认使用现有 `speech_channel` 规则，消息发送仍走平台 robot adapter。
- [X] **原则 VIII — 中文文档与注释**：本计划、研究、数据模型、契约说明、quickstart、CLI 帮助和新增注释均使用中文；命令名、路径、字段名保留原文。

## Project Structure

### Documentation (this feature)

```text
specs/003-cli-mcp-tools/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cli-command-contract.json
│   ├── cli-result-contract.json
│   └── cli-mcp-alignment.md
└── tasks.md
```

### Source Code (repository root)

```text
mcp-platform/
├── pyproject.toml
├── src/
│   ├── cli/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── commands/
│   │   │   ├── service.py
│   │   │   ├── config.py
│   │   │   ├── document.py
│   │   │   ├── report.py
│   │   │   ├── robot.py
│   │   │   └── docs.py
│   │   ├── client.py
│   │   ├── config_writer.py
│   │   ├── validators.py
│   │   ├── interactive.py
│   │   ├── output.py
│   │   └── errors.py
│   ├── core/
│   ├── router/
│   ├── services/
│   ├── adapters/
│   └── docs/
└── tests/
    ├── unit/
    │   ├── test_cli_parser.py
    │   ├── test_cli_validators.py
    │   └── test_cli_output.py
    ├── contract/
    │   ├── test_cli_command_contract.py
    │   └── test_cli_mcp_alignment.py
    └── integration/
        ├── test_cli_service_commands.py
        ├── test_cli_business_commands.py
        └── test_cli_config_commands.py
```

**Structure Decision**: 选择在现有 `mcp-platform/src` 内新增 `cli` 包，避免创建第二个工程或第二套业务内核。CLI 与核心服务通过 `client.py` 和 HTTP/MCP 契约通信；配置类命令只通过 `config_writer.py` 安全修改现有配置文件，不直接构造业务服务对象。打包入口在 `pyproject.toml` 的 `project.scripts` 中暴露，例如 `mcp-platform = "src.cli.main:main"`。

## CLI Architecture

### 命令分组

| 命令组 | 示例命令 | 技术路径 | 说明 |
|---|---|---|---|
| 服务运维命令 | `service status/start/stop/restart/health/ready` | `src.cli.commands.service` + HTTP health/internal | 本地启动可调用 `uvicorn`，远程状态走 HTTP |
| 平台配置命令 | `config init/set/show/validate/credential-status` | `config_writer` + `core.config` 校验 | 支持交互式向导和直接参数传参 |
| 文档操作命令 | `document create/edit/move/export/status` | `/mcp/tools/call` | 映射 `document.*` MCP Tool |
| 报告生成命令 | `report generate/status` | `/mcp/tools/call` | 映射 `report.generate` / `report.get_task` |
| 机器人消息命令 | `robot send/broadcast/history` | `/mcp/tools/call` | 映射 `robot.*` MCP Tool |
| 文档服务管理命令 | `docs status/enable/disable/port/path/openapi` | 配置写入 + docs HTTP | 控制 Swagger 附属服务配置，生产策略不可绕过 |
| 日志诊断与自检命令 | `diagnostics logs/connectivity/permission/recent-failures` | 日志查询 + health/internal + 配置探测 | 聚合日志、连通性、权限和最近失败请求诊断 |

### 调用链路

```text
终端用户
  -> src.cli.main argparse 顶层 parser
  -> command module 参数解析与交互式补全
  -> validators 基于 MCP Tool input_schema / 配置模型校验
  -> client 生成 trace_id 并调用主服务 HTTP 接口
  -> /mcp/tools/call 或 /health /ready /internal/*
  -> 现有 router/services/adapters/storage/docs 架构
  -> output 统一格式化为 human/json/quiet
```

CLI 不直接访问 `DocumentService`、`ReportService`、`RobotService` 或平台 adapter；业务执行必须进入主服务进程，确保鉴权、平台路由、异常处理、审计日志、SSE 事件和 Swagger 契约保持一致。

### 主服务通信机制

- 远程状态查看：优先调用 `/health` 和 `/ready`；必要时调用受保护 `/internal/*`。
- 业务指令下发：统一 POST `/mcp/tools/call`，请求体为 `{ "name": "...", "arguments": {...} }`。
- Swagger 管理：CLI 更新现有 `global_settings.swagger_docs_*` 配置项，并在同一次结果中明确“配置已写入但需重启生效”“配置已写入且刷新状态后可观察”“当前运行时已即时生效”三类状态之一；状态查询可访问 docs 服务 `/openapi.json` 或主服务配置诊断接口。
- 鉴权透传：CLI 支持 `--api-key`、`--bearer-token`、环境变量和配置文件来源，最终转为 `X-API-Key` 或 `Authorization` Header。
- trace 传播：CLI 每次命令生成或透传 `X-Trace-Id`，输出中展示 trace 标识。

### 返回结构对齐

- CLI 默认人类可读输出从统一结果对象渲染，不改变底层业务字段。
- `--output json` 输出必须符合 `contracts/cli-result-contract.json`。
- `--output json` 不得混入非 JSON 文本；`--quiet` 成功时不输出正文，失败时仍通过退出码和结构化诊断保留可排查信息。
- 业务成功时 `data` 字段等于 MCP `{name,result}` 中的 `result` 或其透明包装。
- 业务失败时 `error.code`、`error.message`、`trace_id` 与 MCP/Swagger 错误语义一致。

### 打包与调用

- 本地调用：`python -m src.cli.main ...` 或 `mcp-platform ...`。
- 全局快捷调用：通过 `pyproject.toml [project.scripts]` 安装后提供 `mcp-platform` 命令。
- 独立分发：使用 wheel/zipapp/可执行封装均可，但必须保留同一 Python 包入口和配置发现规则。
- 脱离源码工程时，CLI 通过 `--base-url`、`--config`、环境变量或注册目标定位主服务，不假设当前目录为项目根。

## Phase 0: Research Summary

研究输出见 [research.md](research.md)。关键决策：CLI 使用标准库 `argparse`，业务命令通过 HTTP MCP 主链路执行，配置修改使用结构化 YAML 读写，打包优先 `project.scripts` + wheel，独立分发保留同一入口。

## Phase 1: Design Summary

设计输出：

- [data-model.md](data-model.md)：定义 CLI 命令定义、执行上下文、配置目标、服务目标、输出结果、诊断结果等实体。
- [contracts/cli-command-contract.json](contracts/cli-command-contract.json)：CLI 命令与参数契约。
- [contracts/cli-result-contract.json](contracts/cli-result-contract.json)：CLI 输出结果契约。
- [contracts/cli-mcp-alignment.md](contracts/cli-mcp-alignment.md)：CLI、MCP、Swagger 三方一致性映射。
- [quickstart.md](quickstart.md)：本地调用、全局调用、服务管理、业务命令、Swagger 管理和验证命令。

## Post-Design Constitution Check

- [X] **原则 I — MCP 协议标准化**：CLI 契约明确业务命令必须映射现有 MCP Tool，未新增私有业务协议。
- [X] **原则 II — 钉钉官方 SDK 优先**：CLI 不直接访问平台 SDK，仍由现有 adapter 执行。
- [X] **原则 III — 能力边界清晰分层**：新增 `src/cli` 为入口适配层，业务实现仍在现有 service/adapter/storage 层。
- [X] **原则 IV — 可观测性与操作留痕**：CLI result contract 包含 `trace_id`，业务写操作沿用审计。
- [X] **原则 V — 配置驱动多租户隔离**：配置实体和 quickstart 均要求显式配置路径与密钥保护。
- [X] **原则 VI — 文档统一归档规范**：文档/报告命令仅传参至既有 MCP Tool，归档规则不变。
- [X] **原则 VII — 机器人话术分层管控**：机器人命令保留 `speech_channel` 并复用现有话术配置。
- [X] **原则 VIII — 中文文档与注释**：所有新增规划文档均为中文，契约字段保留原文。

## Complexity Tracking

无宪法违规项；无需复杂度豁免。
