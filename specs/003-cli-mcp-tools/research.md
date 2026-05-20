# Phase 0 Research: CLI 命令行工具技术决策

## Decision: CLI 命令解析采用 Python 标准库 `argparse`

**Rationale**: 当前项目依赖已较多，CLI 的核心诉求是轻量、可分发、跨终端和低维护成本。`argparse` 随 Python 标准库发布，支持子命令、帮助文本、参数校验入口和退出码控制，能够满足服务运维、配置、文档、报告、机器人、Swagger 管理六类命令分组需求。

**Alternatives considered**: `click` 和 `typer` 的开发体验更好，但会新增运行时依赖和打包面；当前需求未要求复杂 TUI 或 shell completion，因此暂不引入。

## Decision: CLI 业务操作统一通过主服务 `/mcp/tools/call` 执行

**Rationale**: 需求明确 CLI 与服务内置接口一一对应，且不得改变原有服务主体架构。通过 HTTP 调用主服务可复用 MCP Tool 契约、平台路由、鉴权、权限、异常处理、审计日志、trace 和 Swagger 文档映射。

**Alternatives considered**: CLI 直接导入 `DocumentService` / `ReportService` / `RobotService` 可减少 HTTP 开销，但会绕过主服务进程、生命周期和审计边界，也不利于独立分发和远程运维。

## Decision: 运维命令通过健康检查、内部接口和配置文件协作完成

**Rationale**: 状态查看使用 `/health`、`/ready`；清理等内部操作使用受保护 `/internal/*`；Swagger 开关和端口修改通过现有配置项完成，并明确提示是否需要重启。这样可以保留主服务和 Swagger 服务架构不变。

**Alternatives considered**: 为 CLI 新增独立管理守护进程可以实现更强进程管理，但会引入第二套运行逻辑，与“CLI 仅辅助运维工具”边界冲突。

## Decision: 配置写入使用结构化 YAML 读写与 Pydantic 校验

**Rationale**: 项目已有 `core.config` Pydantic 模型和 YAML 配置来源。CLI 配置命令先读取 YAML，写入临时文件并校验，再原子替换，避免破坏配置文件。密钥输入通过交互式隐藏输入或环境变量引用，输出时统一脱敏。

**Alternatives considered**: 直接拼接文本修改配置文件实现简单，但容易破坏 YAML 结构、注释和字段类型，不利于安全校验。

## Decision: CLI 输出采用统一结果包装，支持 human/json/quiet 三种模式

**Rationale**: 人工运维需要简洁中文提示，自动化脚本需要结构化 JSON，静默模式需要减少输出但保留退出码和必要诊断。统一结果包装可确保 CLI、MCP 和 Swagger 错误语义一致。

**Alternatives considered**: 每个命令单独格式化输出会更灵活，但容易造成字段漂移和错误提示口径不一致。

## Decision: CLI 打包采用 `project.scripts` + wheel，本地和全局调用共享同一入口

**Rationale**: `pyproject.toml` 原生支持 console script，适合 `pip install -e .` 本地开发和 wheel 全局安装。独立分发可在此基础上扩展 zipapp 或可执行封装，但不改变入口函数和命令契约。

**Alternatives considered**: 单独创建另一个 CLI 项目能隔离发布节奏，但会重复配置模型和契约，增加多仓库一致性成本。

## Decision: Swagger 与 CLI 文档共用运行时 Tool 注册表作为业务来源

**Rationale**: 当前 Swagger OpenAPI 已从 `mcp_router.TOOLS` 生成。CLI 业务命令也以 `TOOLS` 为映射来源，可保证 CLI、MCP、Swagger 三者在业务能力清单、入参和错误语义上对齐。

**Alternatives considered**: 手写 CLI 命令参数表可提升命令体验，但必须通过契约测试与 `TOOLS` 对齐，否则容易形成第二套接口描述。
