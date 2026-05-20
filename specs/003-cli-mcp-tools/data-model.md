# Data Model: CLI 命令行工具

## CLICommandDefinition

**含义**: 一个可执行 CLI 命令或子命令的声明。

**字段**:
- `group`: 命令分组，取值为 `service`、`config`、`document`、`report`、`robot`、`docs`。
- `name`: 子命令名称，例如 `status`、`create`、`generate`。
- `description`: 中文帮助说明。
- `arguments`: 参数定义列表。
- `operation_type`: `admin`、`business`、`diagnostic`、`config`。
- `mcp_tool_name`: 对应 MCP Tool 名称；仅业务命令必填。
- `requires_auth`: 是否需要服务鉴权 Header。
- `risk_level`: `read`、`write`、`dangerous`。

**校验规则**:
- 业务命令 MUST 填写 `mcp_tool_name`。
- `mcp_tool_name` MUST 存在于运行时 `TOOLS`。
- `dangerous` 命令 MUST 支持确认语义或显式 `--yes`。

## CLIArgumentDefinition

**含义**: CLI 参数的声明和校验规则。

**字段**:
- `name`: 参数名。
- `flag`: 命令行参数形式，例如 `--platform`。
- `required`: 是否必填。
- `type`: `string`、`integer`、`boolean`、`array`、`object`、`file`。
- `choices`: 可选枚举值。
- `default`: 默认值。
- `sensitive`: 是否敏感。
- `interactive_prompt`: 交互式提示文本。
- `maps_to`: 映射到 MCP arguments 的字段名。

**校验规则**:
- `sensitive=true` 的值不得明文输出。
- 交互式输入和直接参数同时提供且冲突时，必须要求用户确认最终值。

## CLIExecutionContext

**含义**: 一次 CLI 执行的运行上下文。

**字段**:
- `trace_id`: 调用链追踪标识。
- `base_url`: 主服务地址。
- `config_path`: 主配置文件路径。
- `archive_config_path`: 归档配置文件路径。
- `output_mode`: `human`、`json`、`quiet`。
- `log_level`: `DEBUG`、`INFO`、`WARNING`、`ERROR`。
- `auth_headers`: 鉴权 Header 集合。
- `working_directory`: 当前工作目录。
- `distribution_mode`: `local`、`global`、`standalone`。

**校验规则**:
- `quiet` 模式失败时仍必须保留退出码和结构化诊断。
- `standalone` 模式不得假设当前目录就是项目根目录。

## ServiceTarget

**含义**: CLI 要连接或管理的目标 MCP 服务。

**字段**:
- `base_url`: 核心 MCP 服务地址。
- `health_url`: 健康检查地址。
- `ready_url`: 就绪检查地址。
- `docs_base_url`: Swagger 文档服务地址。
- `source`: `argument`、`environment`、`config`、`discovery`。

**关系**:
- 一个 `CLIExecutionContext` 绑定一个当前 `ServiceTarget`。
- 独立分发 CLI 通过 `ServiceTarget` 定位远程服务。

## CLIResult

**含义**: CLI 对外输出的统一结果包装。

**字段**:
- `ok`: 是否成功。
- `command`: 完整命令路径。
- `operation_type`: 操作类型。
- `trace_id`: trace 标识。
- `data`: 成功数据；业务命令中与 MCP `result` 对齐。
- `error`: 失败对象。
- `warnings`: 警告列表。
- `next_steps`: 建议动作。
- `exit_code`: 进程退出码。

**校验规则**:
- 成功时 `ok=true` 且 `exit_code=0`。
- 失败时 `ok=false` 且 `error.code` 必填。
- 业务失败的 `error.code` MUST 与 MCP 错误语义一致。

## CLIDiagnosticResult

**含义**: 凭证状态、权限检测、连通性测试和日志诊断的结构化结果。

**字段**:
- `target`: 检查目标，例如 `core_service`、`swagger_docs`、`dingtalk`、`feishu`、`database`。
- `status`: `ok`、`warning`、`failed`、`unknown`。
- `message`: 中文摘要。
- `details`: 结构化详情。
- `checked_at`: 检查时间。
- `next_steps`: 建议动作。

**校验规则**:
- 失败结果必须包含可执行建议。
- 敏感字段必须脱敏。

## ConfigMutation

**含义**: CLI 对配置文件的一次变更计划。

**字段**:
- `config_path`: 配置文件路径。
- `section`: 配置节，例如 `dingtalk`、`feishu`、`global_settings`。
- `changes`: 字段变更摘要。
- `requires_restart`: 是否需要重启。
- `backup_path`: 自动备份路径。
- `validation_status`: `pending`、`passed`、`failed`。

**校验规则**:
- 写入前必须创建备份或使用原子替换。
- 写入后必须通过现有 Pydantic 配置模型校验。

## CLIHelpDocument

**含义**: CLI 内置中文帮助、示例和速查信息。

**字段**:
- `command`: 命令路径。
- `summary`: 中文摘要。
- `usage`: 用法。
- `examples`: 示例命令。
- `related_commands`: 相关命令。
- `risk_notice`: 风险提示。

**校验规则**:
- 所有帮助正文必须中文。
- 命令名、参数名、路径和环境变量保留原文。
